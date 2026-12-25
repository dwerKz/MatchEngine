"""The JSON API, independent of how a request arrives: the HTTP server, or Pyodide in the browser."""

import dataclasses
import json
import random
import uuid

from football_sim.engine import Match, MatchEvent
from football_sim.presentation import compute_match_statistics, generate_commentary_line
from football_sim.teams import COLORS, TEAMS

TEAMS_BY_NAME = {t.name: t for t in TEAMS.values()}


@dataclasses.dataclass
class Session:
    match: Match
    commentary_rng: random.Random


SESSIONS: dict[str, Session] = {}


def player_to_dict(player) -> dict:
    return {"name": player.name, "position": player.position.value}


def team_to_dict(team) -> dict:
    primary, secondary = COLORS.get(team.name, ("#555555", "#FFFFFF"))
    return {
        "name": team.name,
        "formation": team.formation.value,
        "colors": {"primary": primary, "secondary": secondary},
        "players": [player_to_dict(p) for p in team.players],
    }


def side_to_dict(match: Match, name: str) -> dict:
    side = match.side(name)
    return {
        **team_to_dict(side.team),
        "bench": [player_to_dict(p) for p in side.bench],
        "injured": sorted(side.injured),
        "sent_off": sorted(side.sent_off),
        "subs_used": side.subs_used,
    }


def match_state(match: Match) -> dict:
    return {
        "home": side_to_dict(match, "home"),
        "away": side_to_dict(match, "away"),
        "stats": dataclasses.asdict(compute_match_statistics(match.result())),
        "finished": match.finished,
    }


def event_to_dict(session: Session, event: MatchEvent) -> dict:
    match, outcome, debug = session.match, event.outcome, event.outcome.debug
    line = generate_commentary_line(event, session.commentary_rng)

    def side_of(team):
        return "home" if team is match.home.team else "away"

    return {
        "type": outcome.event_type.value,
        "zone": debug.zone.value,
        "minute_label": event.minute_label,
        "text": line.removeprefix(f"{event.minute_label} "),
        "possessing_side": side_of(event.possessing_team),
        "acting_side": side_of(outcome.acting_team),
        "player": outcome.player.name if outcome.player else None,
        "is_goal": bool(outcome.shot and outcome.shot.goal),
        "red_card": event.red_card,
        "injury": event.injury,
        "hurt_player": event.injured_player,
        "hurt_side": event.injured_team and side_of(event.injured_team),
        "home_score": event.home_score,
        "away_score": event.away_score,
        "debug": {
            "zone": debug.zone.value,
            "possession_team_name": debug.possession_team_name,
            "possession_ratings": dataclasses.asdict(debug.possession_ratings),
            "event_probabilities": {k.value: v for k, v in debug.event_probabilities.items()},
            "chosen_event_type": debug.chosen_event_type.value,
        },
    }


def next_step(session: Session) -> dict:
    event = session.match.step()
    events = session.match.events
    return {
        "event": event and event_to_dict(session, event),
        "halftime": bool(event and event.half == 2 and events[-2].half == 1),
        **match_state(session.match),
    }


def _create_match(body: dict) -> tuple[int, dict]:
    home, away = TEAMS_BY_NAME.get(body.get("home")), TEAMS_BY_NAME.get(body.get("away"))
    if home is None or away is None:
        return 400, {"error": "echipa necunoscuta"}
    if home is away:
        return 400, {"error": "alege doua echipe diferite"}
    seed = body.get("seed")
    match_id = uuid.uuid4().hex
    SESSIONS[match_id] = Session(Match(home, away, seed=seed), random.Random(seed))
    return 200, {"match_id": match_id, **match_state(SESSIONS[match_id].match)}


def _route(parts: list[str], body: dict | None) -> tuple[int, object]:
    if body is None:  # a GET
        if parts == ["api", "teams"]:
            return 200, [team_to_dict(t) for t in TEAMS.values()]
    elif parts == ["api", "match"]:
        return _create_match(body)
    elif len(parts) == 4 and parts[:2] == ["api", "match"]:
        session = SESSIONS.get(parts[2])
        if session is None:
            return 404, {"error": "meci necunoscut"}
        if parts[3] == "step":
            return 200, next_step(session)
        if parts[3] == "substitute":
            result = session.match.substitute(body["side"], body["out_name"], int(body["bench_index"]))
            return 200, {"result": result, **match_state(session.match)}
    return 404, {"error": "ruta necunoscuta"}


def handle(path: str, body: dict | None = None) -> tuple[int, object]:
    """Answer one request. Returns the HTTP status and the JSON serialisable payload."""
    try:
        return _route(path.strip("/").split("/"), body)
    except (KeyError, ValueError, TypeError) as error:
        return 400, {"error": str(error)}
    except Exception as error:
        return 500, {"error": f"eroare server: {error}"}


def handle_json(path: str, body_json: str | None = None) -> str:
    """The same, with strings in and out: what the browser demo calls."""
    body = None if body_json is None else json.loads(body_json)
    return json.dumps(handle(path, body)[1])
