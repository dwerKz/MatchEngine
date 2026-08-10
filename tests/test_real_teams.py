

import pytest

from football_sim.engine import compute_team_ratings, run_monte_carlo, simulate_match
from football_sim.fixtures import FC_BARCELONA, MANCHESTER_CITY, REAL_FIXTURE_TEAMS, REAL_MADRID
from football_sim.fixtures import STRONG_TEAM, WEAK_TEAM


@pytest.mark.parametrize("team", REAL_FIXTURE_TEAMS, ids=lambda t: t.name)
def test_real_teams_have_elite_level_ratings(team):
    ratings = compute_team_ratings(team)
    assert ratings.attack > 80
    assert ratings.midfield > 75


@pytest.mark.parametrize("team", REAL_FIXTURE_TEAMS, ids=lambda t: t.name)
def test_real_teams_dominate_the_weak_fixture_team(team):
    mc = run_monte_carlo(team, WEAK_TEAM, n=150, seed=1)
    assert mc.home_win_pct > 80


def test_barcelona_vs_real_madrid_simulates_across_many_seeds():
    for seed in range(15):
        result = simulate_match(FC_BARCELONA, REAL_MADRID, seed=seed)
        assert result.home_score >= 0 and result.away_score >= 0


def test_real_teams_produce_a_competitive_matchup_not_a_blowout():


    mc_real_teams = run_monte_carlo(MANCHESTER_CITY, FC_BARCELONA, n=300, seed=1)
    mc_lopsided = run_monte_carlo(STRONG_TEAM, WEAK_TEAM, n=300, seed=1)
    assert mc_real_teams.away_win_pct > mc_lopsided.away_win_pct


def test_famous_players_appear_in_commentary():
    from football_sim.presentation import generate_match_commentary
    import random

    result = simulate_match(FC_BARCELONA, REAL_MADRID, seed=10)
    commentary = generate_match_commentary(result.events, notable_only=False, rng=random.Random(1))
    full_text = " ".join(commentary)

    known_names = {"Lamine Yamal", "R. Lewandowski", "Raphinha", "Pedri", "Gavi",
                   "K. Mbappe", "Vinicius Jr.", "Rodrygo", "J. Bellingham"}
    assert any(name in full_text for name in known_names)


def test_reproducibility_holds_for_real_teams():
    result_a = simulate_match(FC_BARCELONA, MANCHESTER_CITY, seed=5)
    result_b = simulate_match(FC_BARCELONA, MANCHESTER_CITY, seed=5)
    assert result_a.home_score == result_b.home_score
    assert result_a.away_score == result_b.away_score
