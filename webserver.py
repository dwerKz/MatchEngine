

import dataclasses
import json
import sys
import uuid
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from football_sim.engine.live_match import LiveMatch
from football_sim.fixtures import (
    AC_MILAN, ARSENAL, ATLETICO_MADRID, BAYER_LEVERKUSEN, BAYERN_MUNICH, BENFICA,
    BORUSSIA_DORTMUND, CHELSEA, FC_BARCELONA, INTER_MILAN, JUVENTUS, LIVERPOOL,
    MANCHESTER_CITY, MANCHESTER_UNITED, MEDIUM_TEAM, NAPOLI, NEWCASTLE_UNITED,
    PSG, RB_LEIPZIG, REAL_MADRID, STRONG_TEAM, TOTTENHAM, WEAK_TEAM,
)
from football_sim.models import Position

ALL_TEAMS = [
    FC_BARCELONA, REAL_MADRID, MANCHESTER_CITY, LIVERPOOL, ARSENAL, MANCHESTER_UNITED,
    CHELSEA, BAYERN_MUNICH, BORUSSIA_DORTMUND, PSG, INTER_MILAN, AC_MILAN, JUVENTUS,
    NAPOLI, ATLETICO_MADRID, TOTTENHAM, BAYER_LEVERKUSEN, NEWCASTLE_UNITED, RB_LEIPZIG,
    BENFICA, STRONG_TEAM, MEDIUM_TEAM, WEAK_TEAM,
]
TEAMS_BY_NAME = {t.name: t for t in ALL_TEAMS}

TEAM_COLORS = {
    "FC Atlas": ("#2563EB", "#FFFFFF"), "CS Speranta": ("#16A34A", "#FFFFFF"), "AS Fulger": ("#EAB308", "#111111"),
    "FC Barcelona": ("#A50044", "#004D98"), "Real Madrid": ("#FEBE10", "#1A1A2E"), "Manchester City": ("#6CABDD", "#1C2C5B"),
    "Liverpool": ("#C8102E", "#F6EB61"), "Arsenal": ("#EF0107", "#FFFFFF"), "Manchester United": ("#DA291C", "#FBE122"),
    "Chelsea": ("#034694", "#FFFFFF"), "Bayern Munich": ("#DC052D", "#0066B2"), "Borussia Dortmund": ("#FDE100", "#000000"),
    "Paris Saint-Germain": ("#004170", "#DA291C"), "Inter Milan": ("#0068A8", "#000000"), "AC Milan": ("#FB090B", "#000000"),
    "Juventus": ("#000000", "#FFFFFF"), "Napoli": ("#12A0D7", "#FFFFFF"), "Atletico Madrid": ("#CB3524", "#1B4785"),
    "Tottenham Hotspur": ("#FFFFFF", "#132257"), "Bayer Leverkusen": ("#E32221", "#000000"),
    "Newcastle United": ("#241F20", "#FFFFFF"), "RB Leipzig": ("#DD0741", "#FFFFFF"), "Benfica": ("#E30613", "#FFFFFF"),
}


def player_to_dict(p) -> dict:
    a = p.attributes
    d = {"name": p.name, "position": p.position.value}
    for f in ("speed", "passing", "positioning", "stamina", "strength", "vision"):
        d[f] = getattr(a, f)
    if p.position == Position.GK:
        d["reflexes"], d["placement"], d["finishing"], d["tackling"] = a.reflexes, a.placement, 5, 5
    else:
        d["finishing"], d["tackling"], d["reflexes"], d["placement"] = a.finishing, a.tackling, 5, 5
    return d


def team_to_dict(t, bench=None) -> dict:
    primary, secondary = TEAM_COLORS.get(t.name, ("#555555", "#FFFFFF"))
    d = {
        "name": t.name,
        "formation": t.formation.value,
        "tactics": {
            "mentality": t.tactics.mentality.value, "pressing": t.tactics.pressing.value,
            "tempo": t.tactics.tempo.value, "width": t.tactics.width.value,
            "defensiveLine": t.tactics.defensive_line.value,
        },
        "colors": {"primary": primary, "secondary": secondary},
        "players": [player_to_dict(p) for p in t.players],
    }
    if bench is not None:
        d["bench"] = [player_to_dict(p) for p in bench]
    return d


MATCHES: dict[str, LiveMatch] = {}
FRONTEND_PATH = Path(__file__).parent / "webapp" / "index.html"


class Handler(BaseHTTPRequestHandler):
    def _send_json(self, payload, status=200):
        body = json.dumps(payload).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _read_json(self):
        length = int(self.headers.get("Content-Length", 0))
        if length == 0:
            return {}
        return json.loads(self.rfile.read(length).decode("utf-8"))

    def log_message(self, fmt, *args):
        pass

    def do_GET(self):
        if self.path == "/" or self.path == "/index.html":
            try:
                html = FRONTEND_PATH.read_text(encoding="utf-8")
            except FileNotFoundError:
                self.send_error(404, "webapp/index.html lipseste")
                return
            body = html.encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
        elif self.path == "/api/teams":
            self._send_json([team_to_dict(t) for t in ALL_TEAMS])
        else:
            self.send_error(404)

    def do_POST(self):
        try:
            if self.path == "/api/match":
                body = self._read_json()
                home = TEAMS_BY_NAME.get(body.get("home"))
                away = TEAMS_BY_NAME.get(body.get("away"))
                seed = body.get("seed")
                if home is None or away is None:
                    self._send_json({"error": "echipa necunoscuta"}, 400)
                    return
                if home is away:
                    self._send_json({"error": "alege doua echipe diferite"}, 400)
                    return
                match_id = uuid.uuid4().hex
                MATCHES[match_id] = LiveMatch(home, away, seed=seed)
                m = MATCHES[match_id]
                self._send_json({
                    "match_id": match_id,
                    "home": team_to_dict(m.home_team, m.home_bench),
                    "away": team_to_dict(m.away_team, m.away_bench),
                })

            elif self.path.startswith("/api/match/") and self.path.endswith("/step"):
                match_id = self.path.split("/")[3]
                m = MATCHES.get(match_id)
                if m is None:
                    self._send_json({"error": "meci necunoscut"}, 404)
                    return
                event = m.step()
                self._send_json({"event": event, "finished": m.finished})

            elif self.path.startswith("/api/match/") and self.path.endswith("/substitute"):
                match_id = self.path.split("/")[3]
                m = MATCHES.get(match_id)
                if m is None:
                    self._send_json({"error": "meci necunoscut"}, 404)
                    return
                body = self._read_json()
                try:
                    result = m.substitute(body["side"], body["out_name"], int(body["bench_index"]))
                    bench = m.home_bench if body["side"] == "home" else m.away_bench
                    self._send_json({
                        "ok": True, "result": result,
                        "remaining_bench": [player_to_dict(p) for p in bench],
                    })
                except ValueError as e:
                    self._send_json({"error": str(e)}, 400)

            else:
                self.send_error(404)
        except Exception as e:
            self._send_json({"error": f"eroare server: {e}"}, 500)


def main():
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 8420
    server = ThreadingHTTPServer(("localhost", port), Handler)
    print(f"Motor de meci pornit -> http://localhost:{port}")
    print("Apasa Ctrl+C pentru oprire.")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nOprit.")


if __name__ == "__main__":
    main()
