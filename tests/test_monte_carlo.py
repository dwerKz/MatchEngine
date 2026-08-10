

import pytest

from football_sim.engine import run_monte_carlo
from football_sim.fixtures import MEDIUM_TEAM, STRONG_TEAM, WEAK_TEAM, mirror_team


def test_percentages_sum_to_100():
    result = run_monte_carlo(STRONG_TEAM, WEAK_TEAM, n=200, seed=1)
    assert result.home_win_pct + result.draw_pct + result.away_win_pct == pytest.approx(100.0)


def test_scoreline_counts_sum_to_n():
    result = run_monte_carlo(STRONG_TEAM, WEAK_TEAM, n=200, seed=1)
    assert sum(result.scoreline_counts.values()) == 200


def test_average_total_goals_equals_sum_of_home_and_away():
    result = run_monte_carlo(STRONG_TEAM, WEAK_TEAM, n=200, seed=1)
    assert result.average_total_goals == pytest.approx(result.average_home_goals + result.average_away_goals)


def test_most_common_scorelines_are_sorted_descending():
    result = run_monte_carlo(STRONG_TEAM, WEAK_TEAM, n=300, seed=1)
    top = result.most_common_scorelines(top=5)
    counts = [count for _, count in top]
    assert counts == sorted(counts, reverse=True)


def test_same_seed_reproduces_identical_monte_carlo_run():
    result_a = run_monte_carlo(STRONG_TEAM, WEAK_TEAM, n=150, seed=99)
    result_b = run_monte_carlo(STRONG_TEAM, WEAK_TEAM, n=150, seed=99)
    assert result_a.scoreline_counts == result_b.scoreline_counts
    assert result_a.home_win_pct == result_b.home_win_pct
    assert result_a.average_home_goals == result_b.average_home_goals


def test_equal_teams_average_around_2_5_to_2_8_total_goals():
    away_clone = mirror_team(MEDIUM_TEAM)
    result = run_monte_carlo(MEDIUM_TEAM, away_clone, n=1000, seed=1)


    assert 2.2 < result.average_total_goals < 3.1


def test_equal_teams_home_win_pct_reflects_home_advantage():
    away_clone = mirror_team(MEDIUM_TEAM)
    result = run_monte_carlo(MEDIUM_TEAM, away_clone, n=1000, seed=1)


    assert result.home_win_pct > result.away_win_pct
    assert 30 < result.home_win_pct < 60


def test_much_weaker_team_rarely_wins_but_not_never():
    result = run_monte_carlo(STRONG_TEAM, WEAK_TEAM, n=1000, seed=1)

    assert 0 < result.away_win_pct < 15
    assert result.home_win_pct > 60


def test_much_stronger_team_wins_more_often_at_home_than_when_away():


    strong_at_home = run_monte_carlo(STRONG_TEAM, WEAK_TEAM, n=800, seed=2)
    strong_away = run_monte_carlo(WEAK_TEAM, STRONG_TEAM, n=800, seed=2)
    assert strong_at_home.home_win_pct > strong_away.away_win_pct


def test_small_rating_difference_produces_competitive_match():


    from football_sim.fixtures import weaken_team

    slightly_weaker = weaken_team(MEDIUM_TEAM, delta=2)

    lopsided = run_monte_carlo(STRONG_TEAM, WEAK_TEAM, n=600, seed=3)
    close = run_monte_carlo(MEDIUM_TEAM, slightly_weaker, n=600, seed=3)


    assert close.away_win_pct > lopsided.away_win_pct
    assert close.home_win_pct < lopsided.home_win_pct

    assert close.home_win_pct > close.away_win_pct


def test_weaken_team_produces_lower_ratings_but_valid_team():
    from football_sim.engine import compute_team_ratings
    from football_sim.fixtures import weaken_team

    weaker = weaken_team(MEDIUM_TEAM, delta=2)
    base_ratings = compute_team_ratings(MEDIUM_TEAM)
    weaker_ratings = compute_team_ratings(weaker)

    assert weaker_ratings.attack < base_ratings.attack
    assert weaker_ratings.midfield < base_ratings.midfield
    assert weaker_ratings.defense < base_ratings.defense
    assert weaker.name != MEDIUM_TEAM.name
