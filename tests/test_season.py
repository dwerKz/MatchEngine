import pytest

from football_sim.cli import main
from football_sim.engine import season_odds, simulate_season
from football_sim.teams import LEAGUE_20

FOUR = LEAGUE_20[:4]


def test_every_team_plays_each_other_home_and_away():
    table = simulate_season(FOUR, seed=1)
    assert [row.played for row in table] == [6, 6, 6, 6]
    assert sum(row.goals_for for row in table) == sum(row.goals_against for row in table)
    draws = sum(row.drawn for row in table) // 2
    assert sum(row.points for row in table) == 3 * (12 - draws) + 2 * draws


def test_table_is_ordered_and_reproducible():
    table = simulate_season(FOUR, seed=7)
    keys = [(row.points, row.goal_difference, row.goals_for) for row in table]
    assert keys == sorted(keys, reverse=True)
    assert table == simulate_season(FOUR, seed=7)


def test_title_odds_add_up_and_do_not_depend_on_the_number_of_processes():
    odds = season_odds(FOUR, seasons=12, seed=3)
    assert sum(o.title_pct for o in odds) == pytest.approx(100.0)
    assert odds == season_odds(FOUR, seasons=12, seed=3, jobs=2)


def test_season_command_prints_a_table_or_the_odds(capsys):
    main(["season", "--seed", "1"])
    out = capsys.readouterr().out
    assert "Pct" in out and "Real Madrid" in out
    main(["season", "-n", "2", "--seed", "1"])
    assert "Titlu" in capsys.readouterr().out
