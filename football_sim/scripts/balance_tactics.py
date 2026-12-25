"""Goal difference each tactic gains against a neutral copy of the same team.

Run after touching tactic numbers: python3 -m football_sim.scripts.balance_tactics [matches]
Values near zero mean the option is a trade-off and not a free upgrade.
"""

import dataclasses
import sys

from football_sim.engine import simulate_match
from football_sim.models import DefensiveLine, Mentality, Pressing, TacticalInstructions, Tempo, Width
from football_sim.teams import TEAMS

OPTIONS = {
    "mentality": (Mentality.DEFENSIVE, Mentality.OFFENSIVE),
    "pressing": (Pressing.LOW, Pressing.HIGH),
    "width": (Width.NARROW, Width.WIDE),
    "tempo": (Tempo.SLOW, Tempo.FAST),
    "defensive_line": (DefensiveLine.LOW, DefensiveLine.HIGH),
}


def goal_difference(tactics: TacticalInstructions, seeds: int) -> float:
    total = 0
    for key in ("napoli", "chelsea"):
        neutral = dataclasses.replace(TEAMS[key], name="neutral", tactics=TacticalInstructions())
        mine = dataclasses.replace(TEAMS[key], tactics=tactics)
        for seed in range(seeds):
            home = simulate_match(mine, neutral, seed=seed)
            away = simulate_match(neutral, mine, seed=seed)
            total += home.home_score - home.away_score + away.away_score - away.home_score
    return total / (4 * seeds)


def main() -> None:
    seeds = max(1, int(sys.argv[1]) // 4) if len(sys.argv) > 1 else 750
    print(f"goal difference per match against a neutral copy ({4 * seeds} matches each)")
    for field, values in OPTIONS.items():
        for value in values:
            tactics = dataclasses.replace(TacticalInstructions(), **{field: value})
            print(f"  {field:15} {value.value:10} {goal_difference(tactics, seeds):+.3f}", flush=True)


if __name__ == "__main__":
    main()
