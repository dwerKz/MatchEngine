"""Random search for the config numbers that bring simulated averages closest to real matches.

Usage: python3 -m football_sim.scripts.calibrate [seconds]
It prints the best values found; copy the ones you want into engine/config.py.
"""

import random
import sys
import time

from analysis.real_data import averages
from football_sim.engine import config, discipline, events, match, simulate_match
from football_sim.models.pitch import EventType, Zone
from football_sim.presentation import compute_match_statistics
from football_sim.teams import LEAGUE_20

# how far off each average may be before it costs one point of loss
TOLERANCES = {
    "goals": 0.08, "shots": 0.8, "shots_on_target": 0.35, "fouls": 0.7, "corners": 0.35,
    "yellow_cards": 0.15, "red_cards": 0.025, "home_wins": 0.012, "draws": 0.01,
}
# search bounds; shot, on_target and duration multiply the ranges in config.py
BOUNDS = {
    "foul_defense": (0.15, 0.8), "foul_midfield": (0.25, 0.85), "foul_attack": (0.15, 0.45),
    "corner": (0.25, 0.6), "shot": (0.6, 1.3), "long_shot": (0.01, 0.07), "on_target": (0.7, 1.3),
    "save": (0.25, 0.55), "duration": (0.6, 1.4), "yellow": (0.07, 0.25), "red": (0.0002, 0.006),
    "home": (3.0, 14.0),
}
_ORIGINAL = {
    "shot": config.ATTACK_SHOT_RANGE,
    "on_target": config.ON_TARGET_RANGE,
    "duration": dict(config.EVENT_DURATION_RANGES),
}


def current() -> dict:
    return {
        "foul_defense": config.FOUL_SHARE_OF_REMAINDER[Zone.DEFENSE],
        "foul_midfield": config.FOUL_SHARE_OF_REMAINDER[Zone.MIDFIELD],
        "foul_attack": config.FOUL_SHARE_OF_REMAINDER[Zone.ATTACK],
        "corner": config.CORNER_SHARE_OF_REMAINDER,
        "shot": 1.0, "long_shot": config.MIDFIELD_LONG_SHOT_PROBABILITY, "on_target": 1.0,
        "save": config.SAVE_RANGE[0], "duration": 1.0,
        "yellow": config.YELLOW_CARD_BASE_PROBABILITY, "red": config.RED_CARD_DIRECT_PROBABILITY,
        "home": config.HOME_ADVANTAGE_BONUS,
    }


def apply(p: dict) -> None:
    events.FOUL_SHARE_OF_REMAINDER = {
        Zone.DEFENSE: p["foul_defense"], Zone.MIDFIELD: p["foul_midfield"], Zone.ATTACK: p["foul_attack"],
    }
    events.CORNER_SHARE_OF_REMAINDER = p["corner"]
    events.ATTACK_SHOT_RANGE = tuple(v * p["shot"] for v in _ORIGINAL["shot"])
    events.MIDFIELD_LONG_SHOT_PROBABILITY = p["long_shot"]
    events.ON_TARGET_RANGE = tuple(v * p["on_target"] for v in _ORIGINAL["on_target"])
    events.SAVE_RANGE = (p["save"], config.SAVE_RANGE[1])
    events.HOME_ADVANTAGE_BONUS = p["home"]
    match.EVENT_DURATION_RANGES = {
        kind: (low * p["duration"], high * p["duration"]) for kind, (low, high) in _ORIGINAL["duration"].items()
    }
    discipline.YELLOW_CARD_BASE_PROBABILITY = p["yellow"]
    discipline.RED_CARD_DIRECT_PROBABILITY = p["red"]


def measure(matches: int) -> dict:
    totals = dict.fromkeys(TOLERANCES, 0.0)
    for seed in range(matches):
        home, away = random.Random(seed).sample(LEAGUE_20, 2)
        result = simulate_match(home, away, seed=seed)
        stats = compute_match_statistics(result)
        for name in totals:
            if name not in ("home_wins", "draws"):
                totals[name] += getattr(stats.home, name) + getattr(stats.away, name)
        totals["home_wins"] += result.home_score > result.away_score
        totals["draws"] += result.home_score == result.away_score
    return {name: total / matches for name, total in totals.items()}


def loss(simulated: dict, target: dict) -> float:
    return sum(((simulated[n] - target[n]) / tolerance) ** 2 for n, tolerance in TOLERANCES.items())


def main() -> None:
    seconds = float(sys.argv[1]) if len(sys.argv) > 1 else 600
    target, rng = averages(), random.Random()
    best = current()
    apply(best)
    best_loss = loss(measure(800), target)
    deadline = time.time() + seconds
    while time.time() < deadline:
        candidate = dict(best)
        for name in rng.sample(list(BOUNDS), rng.choice((1, 2, 3))):
            low, high = BOUNDS[name]
            candidate[name] = min(high, max(low, candidate[name] + rng.gauss(0, (high - low) * 0.06)))
        apply(candidate)
        candidate_loss = loss(measure(800), target)
        if candidate_loss < best_loss:
            best, best_loss = candidate, candidate_loss
            print(f"loss {best_loss:7.1f}", {k: round(v, 4) for k, v in best.items()}, flush=True)
    apply(best)
    simulated = measure(2000)
    for name in TOLERANCES:
        print(f"{name:16} simulated {simulated[name]:6.3f}   real {target[name]:6.3f}")


if __name__ == "__main__":
    main()
