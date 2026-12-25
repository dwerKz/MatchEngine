

import random
from collections import Counter
from dataclasses import dataclass

from football_sim.engine.match import simulate_match
from football_sim.models import Team

DEFAULT_TRIALS = 1000


@dataclass(frozen=True)
class MonteCarloResult:
    home_team: Team
    away_team: Team
    n: int
    scoreline_counts: dict[tuple[int, int], int]
    home_win_pct: float
    draw_pct: float
    away_win_pct: float
    average_home_goals: float
    average_away_goals: float

    @property
    def average_total_goals(self) -> float:
        return self.average_home_goals + self.average_away_goals

    def most_common_scorelines(self, top: int = 10) -> list[tuple[tuple[int, int], int]]:
        return Counter(self.scoreline_counts).most_common(top)


def run_monte_carlo(
    home_team: Team, away_team: Team, n: int = DEFAULT_TRIALS, seed: int | None = None
) -> MonteCarloResult:

    if n < 1:
        raise ValueError("n trebuie sa fie cel putin 1")

    master_rng = random.Random(seed)

    scoreline_counts: Counter[tuple[int, int]] = Counter()
    home_wins = draws = away_wins = 0
    total_home_goals = total_away_goals = 0

    for _ in range(n):
        match_seed = master_rng.randrange(2**32)
        result = simulate_match(home_team, away_team, seed=match_seed)

        scoreline_counts[(result.home_score, result.away_score)] += 1
        total_home_goals += result.home_score
        total_away_goals += result.away_score

        if result.home_score > result.away_score:
            home_wins += 1
        elif result.home_score == result.away_score:
            draws += 1
        else:
            away_wins += 1

    return MonteCarloResult(
        home_team=home_team,
        away_team=away_team,
        n=n,
        scoreline_counts=dict(scoreline_counts),
        home_win_pct=100 * home_wins / n,
        draw_pct=100 * draws / n,
        away_win_pct=100 * away_wins / n,
        average_home_goals=total_home_goals / n,
        average_away_goals=total_away_goals / n,
    )
