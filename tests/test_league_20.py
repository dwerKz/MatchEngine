

import pytest

from football_sim.engine import compute_team_ratings, simulate_match
from football_sim.fixtures import LEAGUE_20, ATLETICO_MADRID, PSG, BAYERN_MUNICH, MANCHESTER_UNITED


def test_league_has_exactly_20_teams():
    assert len(LEAGUE_20) == 20


def test_all_league_teams_have_unique_names():
    names = [t.name for t in LEAGUE_20]
    assert len(names) == len(set(names))


@pytest.mark.parametrize("team", LEAGUE_20, ids=lambda t: t.name)
def test_every_league_team_simulates_a_match_without_error(team):


    opponent = PSG if team is not PSG else BAYERN_MUNICH
    result = simulate_match(team, opponent, seed=1)
    assert result.home_score >= 0 and result.away_score >= 0


def test_atletico_madrid_has_highest_defense_lowest_attack_ratio():


    ratings = {t.name: compute_team_ratings(t) for t in LEAGUE_20}
    atletico = ratings["Atletico Madrid"]
    assert atletico.defense == max(r.defense for r in ratings.values())
    assert atletico.attack < sorted(r.attack for r in ratings.values())[10]


def test_manchester_united_rated_below_the_elite_tier():

    from football_sim.fixtures import FC_BARCELONA, REAL_MADRID, MANCHESTER_CITY

    united = compute_team_ratings(MANCHESTER_UNITED)
    for elite in (FC_BARCELONA, REAL_MADRID, MANCHESTER_CITY):
        assert united.attack < compute_team_ratings(elite).attack


def test_league_teams_reproducible_with_seed():
    result_a = simulate_match(BAYERN_MUNICH, PSG, seed=7)
    result_b = simulate_match(BAYERN_MUNICH, PSG, seed=7)
    assert result_a.home_score == result_b.home_score
    assert result_a.away_score == result_b.away_score
