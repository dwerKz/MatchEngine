

import dataclasses
import random

from football_sim.engine.match_loop import (
    REGULATION_HALF_MINUTES,
    _build_state,
    _compute_stoppage_minutes,
    _current_ratings,
    _event_duration,
    _resolve_card,
    _resolve_injury,
)
from football_sim.engine.probability_engine import EventType, Zone, decide_next_event, generate_match_noise
from football_sim.fixtures.bench import generate_bench
from football_sim.models import GoalkeeperAttributes, Position, Team


class LiveMatch:
    def __init__(self, home_team: Team, away_team: Team, seed: int | None = None):
        if home_team is away_team:
            raise ValueError(
                "home_team si away_team nu pot fi acelasi obiect Python - "
                "foloseste football_sim.fixtures.mirror_team()."
            )
        self.home_team = home_team
        self.away_team = away_team
        self.seed = seed

        bench_seed = (seed if seed is not None else random.randrange(2**31))
        self.home_bench = generate_bench(home_team, seed=bench_seed * 2 + 1)
        self.away_bench = generate_bench(away_team, seed=bench_seed * 2 + 2)

        self.rng = random.Random(seed)
        self.home_noise = generate_match_noise(self.rng)
        self.away_noise = generate_match_noise(self.rng)

        self.half = 1
        self.minute_in_half = 0.0
        self.zone = Zone.MIDFIELD
        self.possession_team = home_team
        self.stoppage_target: float | None = None
        self.stoppage_minutes = 0
        self.fouls_this_half = 0
        self.changes_this_half = 0
        self.first_half_stoppage = 0
        self.home_score = 0
        self.away_score = 0
        self.home_removed: set[str] = set()
        self.away_removed: set[str] = set()
        self.home_yellow_counts: dict[str, int] = {}
        self.away_yellow_counts: dict[str, int] = {}
        self.finished = False
        self.pending_halftime = False
        self.home_subs_used = 0
        self.away_subs_used = 0

    def elapsed_offset(self) -> float:
        return 0.0 if self.half == 1 else REGULATION_HALF_MINUTES + self.first_half_stoppage

    def substitute(self, side: str, out_name: str, bench_index: int) -> dict:

        if side not in ("home", "away"):
            raise ValueError("side trebuie sa fie 'home' sau 'away'")
        team = self.home_team if side == "home" else self.away_team
        bench = self.home_bench if side == "home" else self.away_bench
        removed = self.home_removed if side == "home" else self.away_removed

        if out_name in removed:
            raise ValueError(f"'{out_name}' e deja scos din teren (cartonas rosu/accidentare)")
        if bench_index < 0 or bench_index >= len(bench):
            raise ValueError("index de banca invalid")

        idx = next((i for i, p in enumerate(team.players) if p.name == out_name), None)
        if idx is None:
            raise ValueError(f"jucatorul '{out_name}' nu e in teren")

        out_player = team.players[idx]
        bench_player = bench[bench_index]
        out_is_gk = out_player.position == Position.GK
        bench_is_gk = isinstance(bench_player.attributes, GoalkeeperAttributes)
        if out_is_gk != bench_is_gk:
            raise ValueError(
                "un portar poate fi inlocuit doar cu alt portar, si un jucator de camp "
                "doar cu alt jucator de camp"
            )

        incoming = dataclasses.replace(bench_player, position=out_player.position)
        team.players[idx] = incoming
        bench.pop(bench_index)

        if side == "home":
            self.home_subs_used += 1
        else:
            self.away_subs_used += 1

        return {"out": out_player.name, "in": incoming.name, "position": out_player.position.value}

    def step(self) -> dict | None:

        if self.finished:
            return None

        if self.pending_halftime:
            self.pending_halftime = False
            self.half = 2
            self.minute_in_half = 0.0
            self.zone = Zone.MIDFIELD
            self.possession_team = self.away_team
            self.stoppage_target = None
            self.stoppage_minutes = 0
            self.fouls_this_half = 0
            self.changes_this_half = 0
            return {"type": "halftime", "minute_label": "PAUZA", "half": 2}

        is_stoppage_time = self.stoppage_target is not None
        total_elapsed = self.elapsed_offset() + self.minute_in_half

        home_ratings_now = _current_ratings(
            self.home_team, [], total_elapsed, True, self.home_noise, frozenset(self.home_removed)
        )
        away_ratings_now = _current_ratings(
            self.away_team, [], total_elapsed, False, self.away_noise, frozenset(self.away_removed)
        )
        state = _build_state(
            self.zone, self.possession_team, self.home_team, home_ratings_now, self.away_team, away_ratings_now,
            frozenset(self.home_removed), frozenset(self.away_removed),
        )
        outcome = decide_next_event(state, self.rng)
        duration = _event_duration(outcome, self.rng)

        acting_is_home = outcome.acting_team is self.home_team
        acting_removed = self.home_removed if acting_is_home else self.away_removed
        acting_yellow_counts = self.home_yellow_counts if acting_is_home else self.away_yellow_counts

        yellow_card = red_card = second_yellow = injury = False
        sent_off_player = None

        if outcome.event_type == EventType.FOUL:
            self.fouls_this_half += 1
            yellow_card, red_card, second_yellow = _resolve_card(outcome, acting_yellow_counts, self.rng)
            if yellow_card and not red_card:
                acting_yellow_counts[outcome.player.name] = acting_yellow_counts.get(outcome.player.name, 0) + 1
            injury = _resolve_injury(outcome, self.rng)
        elif outcome.event_type == EventType.POSSESSION_CHANGE:
            self.changes_this_half += 1
            injury = _resolve_injury(outcome, self.rng)

        if (red_card or injury) and outcome.player is not None:
            sent_off_player = outcome.player.name
            acting_removed.add(outcome.player.name)

        is_goal = False
        if outcome.event_type == EventType.SHOT and outcome.shot is not None and outcome.shot.goal:
            if outcome.acting_team is self.home_team:
                self.home_score += 1
            else:
                self.away_score += 1
            is_goal = True

        minute_label = self._minute_label(is_stoppage_time)

        record = {
            "type": outcome.event_type.value,
            "half": self.half,
            "minute_label": minute_label,
            "is_stoppage": is_stoppage_time,
            "zone": self.zone.value,
            "possessing_side": "home" if self.possession_team is self.home_team else "away",
            "acting_side": "home" if acting_is_home else "away",
            "player": outcome.player.name if outcome.player else None,
            "is_goal": is_goal,
            "yellow_card": yellow_card,
            "red_card": red_card,
            "second_yellow": second_yellow,
            "injury": injury,
            "sent_off_player": sent_off_player,
            "home_score": self.home_score,
            "away_score": self.away_score,
            "shot": self._shot_dict(outcome),
            "debug": self._debug_dict(outcome),
        }

        self.minute_in_half += duration
        self.zone = outcome.next_zone
        self.possession_team = outcome.next_possession_team

        if self.stoppage_target is None and self.minute_in_half >= REGULATION_HALF_MINUTES:
            self.stoppage_minutes = _compute_stoppage_minutes(self.fouls_this_half, self.changes_this_half)
            self.stoppage_target = REGULATION_HALF_MINUTES + self.stoppage_minutes

        if self.stoppage_target is not None and self.minute_in_half >= self.stoppage_target:
            if self.half == 1:
                self.first_half_stoppage = self.stoppage_minutes
                self.pending_halftime = True
            else:
                self.finished = True

        return record

    def _shot_dict(self, outcome):
        if outcome.shot is None:
            return None
        s = outcome.shot
        return {
            "on_target": s.on_target,
            "goal": s.goal,
            "shooter": s.shooter.name,
            "goalkeeper": s.goalkeeper.name,
            "defender": s.defender.name if s.defender else None,
            "on_target_probability": s.on_target_probability,
            "save_probability": s.save_probability,
        }

    def _debug_dict(self, outcome):
        d = outcome.debug
        if d is None:
            return None
        return {
            "zone": d.zone.value,
            "possession_team_name": d.possession_team_name,
            "other_team_name": d.other_team_name,
            "possession_ratings": dataclasses.asdict(d.possession_ratings),
            "other_ratings": dataclasses.asdict(d.other_ratings),
            "event_probabilities": {k.value: v for k, v in d.event_probabilities.items()},
            "chosen_event_type": d.chosen_event_type.value,
        }

    def _minute_label(self, is_stoppage: bool) -> str:
        base = 0 if self.half == 1 else 45
        whole = int(self.minute_in_half) + 1
        if not is_stoppage:
            return f"{base + whole}'"
        added = whole - 45
        return f"{base + 45}+{added}'"
