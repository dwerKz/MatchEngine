"""A double round robin season and the odds that come out of simulating many of them."""

import itertools
import random
from concurrent.futures import ProcessPoolExecutor
from dataclasses import dataclass

from football_sim.engine.match import simulate_match
from football_sim.models import Team

TOP_PLACES = 4


@dataclass
class Standing:
    team: str
    played: int = 0
    won: int = 0
    drawn: int = 0
    lost: int = 0
    goals_for: int = 0
    goals_against: int = 0

    @property
    def points(self) -> int:
        return 3 * self.won + self.drawn

    @property
    def goal_difference(self) -> int:
        return self.goals_for - self.goals_against

    def add(self, scored: int, conceded: int) -> None:
        self.played += 1
        self.goals_for += scored
        self.goals_against += conceded
        self.won += scored > conceded
        self.drawn += scored == conceded
        self.lost += scored < conceded


@dataclass(frozen=True)
class SeasonOdds:
    team: str
    title_pct: float
    top_four_pct: float
    average_points: float


def simulate_season(teams: list[Team], seed: int | None = None) -> list[Standing]:
    """Everyone meets everyone home and away; returns the final table, best first."""
    rng = random.Random(seed)
    table = {team.name: Standing(team.name) for team in teams}
    for home, away in itertools.permutations(teams, 2):
        result = simulate_match(home, away, seed=rng.randrange(2**31))
        table[home.name].add(result.home_score, result.away_score)
        table[away.name].add(result.away_score, result.home_score)
    return sorted(table.values(), key=lambda s: (-s.points, -s.goal_difference, -s.goals_for, s.team))


def _season_task(task: tuple) -> list[Standing]:
    return simulate_season(*task)


def season_odds(teams: list[Team], seasons: int, seed: int | None = None, jobs: int = 1) -> list[SeasonOdds]:
    if seasons < 1:
        raise ValueError("numarul de sezoane trebuie sa fie cel putin 1")
    rng = random.Random(seed)
    tasks = [(teams, rng.randrange(2**31)) for _ in range(seasons)]
    if jobs > 1:
        with ProcessPoolExecutor(max_workers=jobs) as pool:
            tables = list(pool.map(_season_task, tasks))
    else:
        tables = [_season_task(task) for task in tasks]

    titles, top, points = ({team.name: 0 for team in teams} for _ in range(3))
    for table in tables:
        titles[table[0].team] += 1
        for place, row in enumerate(table):
            points[row.team] += row.points
            top[row.team] += place < TOP_PLACES
    odds = [
        SeasonOdds(n, 100 * titles[n] / seasons, 100 * top[n] / seasons, points[n] / seasons) for n in titles
    ]
    return sorted(odds, key=lambda o: (-o.title_pct, -o.average_points, o.team))
