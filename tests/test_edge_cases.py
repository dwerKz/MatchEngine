

import dataclasses

import pytest

from football_sim.engine.config import RATING_CEILING
from football_sim.engine import compute_team_ratings, run_monte_carlo, simulate_match
from football_sim.engine.events import _event_probabilities
from football_sim.teams import STRONG_TEAM, WEAK_TEAM
from football_sim.models import (
    DefensiveLine,
    FormationType,
    GoalkeeperAttributes,
    Mentality,
    OutfieldAttributes,
    Player,
    Position,
    Pressing,
    TacticalInstructions,
    Team,
    Tempo,
    Width,
    slots_for,
)


def _uniform_team(name: str, value: int, formation: FormationType, tactics: TacticalInstructions) -> Team:

    players = []
    for i, pos in enumerate(slots_for(formation)):
        if pos == Position.GK:
            attrs = GoalkeeperAttributes(
                speed=value, passing=value, reflexes=value, placement=value,
                positioning=value, stamina=value, strength=value, vision=value,
            )
        else:
            attrs = OutfieldAttributes(
                speed=value, passing=value, finishing=value, tackling=value,
                positioning=value, stamina=value, strength=value, vision=value,
            )
        players.append(Player(name=f"{name} J{i}", position=pos, attributes=attrs))
    return Team(name=name, players=players, formation=formation, tactics=tactics)


MAX_TEAM = _uniform_team("Maxima", 20, FormationType.F_433, TacticalInstructions())
MIN_TEAM = _uniform_team("Minima", 1, FormationType.F_352, TacticalInstructions())


def test_max_team_ratings_stay_within_bounds():
    ratings = compute_team_ratings(MAX_TEAM)
    for value in (ratings.attack, ratings.midfield, ratings.defense, ratings.possession):
        assert 0 <= value <= RATING_CEILING


def test_min_team_ratings_stay_within_bounds():
    ratings = compute_team_ratings(MIN_TEAM)
    for value in (ratings.attack, ratings.midfield, ratings.defense, ratings.possession):
        assert 0 <= value <= RATING_CEILING


def test_max_team_ratings_far_exceed_min_team_ratings():
    max_ratings = compute_team_ratings(MAX_TEAM)
    min_ratings = compute_team_ratings(MIN_TEAM)
    assert max_ratings.attack > min_ratings.attack + 50
    assert max_ratings.midfield > min_ratings.midfield + 50
    assert max_ratings.defense > min_ratings.defense + 20


@pytest.mark.parametrize("seed", range(10))
def test_max_vs_min_team_match_simulates_without_error(seed):


    result = simulate_match(MAX_TEAM, MIN_TEAM, seed=seed)
    assert result.home_score >= 0
    assert result.away_score >= 0


def test_max_team_wins_overwhelmingly_against_min_team():
    mc = run_monte_carlo(MAX_TEAM, MIN_TEAM, n=200, seed=1)
    assert mc.home_win_pct >= 88.0
    assert mc.average_home_goals > mc.average_away_goals * 5


def test_max_vs_min_event_probabilities_still_sum_to_one():
    from football_sim.engine.events import MatchState, Zone, compute_effective_ratings

    max_ratings = compute_effective_ratings(compute_team_ratings(MAX_TEAM), is_home=True, match_noise=0.0)
    min_ratings = compute_effective_ratings(compute_team_ratings(MIN_TEAM), is_home=False, match_noise=0.0)

    for zone in Zone:
        state = MatchState(zone=zone, possession_team=MAX_TEAM, possession_ratings=max_ratings,
                            other_team=MIN_TEAM, other_ratings=min_ratings)
        probs = _event_probabilities(state)
        assert sum(probs.values()) == pytest.approx(1.0)
        assert all(p >= 0 for p in probs.values())


@pytest.mark.parametrize("formation", list(FormationType))
def test_both_teams_same_formation_simulates_fine(formation):


    from football_sim.cli import remap_formation

    home = remap_formation(STRONG_TEAM, formation)
    away = remap_formation(WEAK_TEAM, formation)
    assert home.formation == away.formation == formation

    result = simulate_match(home, away, seed=1)
    assert result.home_score >= 0 and result.away_score >= 0


MOST_OFFENSIVE_TACTICS = TacticalInstructions(
    mentality=Mentality.OFFENSIVE, pressing=Pressing.HIGH, tempo=Tempo.FAST,
    width=Width.WIDE, defensive_line=DefensiveLine.HIGH,
)
MOST_DEFENSIVE_TACTICS = TacticalInstructions(
    mentality=Mentality.DEFENSIVE, pressing=Pressing.LOW, tempo=Tempo.SLOW,
    width=Width.NARROW, defensive_line=DefensiveLine.LOW,
)


def test_extreme_tactics_ratings_stay_within_bounds():
    offensive_team = dataclasses.replace(STRONG_TEAM, tactics=MOST_OFFENSIVE_TACTICS)
    defensive_team = dataclasses.replace(STRONG_TEAM, tactics=MOST_DEFENSIVE_TACTICS)

    for team in (offensive_team, defensive_team):
        ratings = compute_team_ratings(team)
        for value in (ratings.attack, ratings.midfield, ratings.defense, ratings.possession):
            assert 0 <= value <= RATING_CEILING


def test_extreme_offensive_tactics_raise_attack_and_lower_defense_vs_extreme_defensive():
    offensive_team = dataclasses.replace(WEAK_TEAM, tactics=MOST_OFFENSIVE_TACTICS, name="Ofensiva extrema")
    defensive_team = dataclasses.replace(WEAK_TEAM, tactics=MOST_DEFENSIVE_TACTICS, name="Defensiva extrema")

    offensive_ratings = compute_team_ratings(offensive_team)
    defensive_ratings = compute_team_ratings(defensive_team)

    assert offensive_ratings.attack > defensive_ratings.attack
    assert offensive_ratings.defense < defensive_ratings.defense


@pytest.mark.parametrize("seed", range(5))
def test_extreme_tactics_match_simulates_without_error(seed):
    home = dataclasses.replace(STRONG_TEAM, tactics=MOST_OFFENSIVE_TACTICS)
    away = dataclasses.replace(WEAK_TEAM, tactics=MOST_DEFENSIVE_TACTICS, name="AS Fulger (defensiv extrem)")
    result = simulate_match(home, away, seed=seed)
    assert result.home_score >= 0 and result.away_score >= 0


def test_extreme_tactics_event_probabilities_still_sum_to_one():
    from football_sim.engine.events import MatchState, Zone, compute_effective_ratings

    home = dataclasses.replace(STRONG_TEAM, tactics=MOST_OFFENSIVE_TACTICS)
    away = dataclasses.replace(WEAK_TEAM, tactics=MOST_DEFENSIVE_TACTICS, name="AS Fulger (defensiv extrem)")

    home_ratings = compute_effective_ratings(compute_team_ratings(home), is_home=True, match_noise=0.0)
    away_ratings = compute_effective_ratings(compute_team_ratings(away), is_home=False, match_noise=0.0)

    for zone in Zone:
        state = MatchState(zone=zone, possession_team=home, possession_ratings=home_ratings,
                            other_team=away, other_ratings=away_ratings)
        probs = _event_probabilities(state)
        assert sum(probs.values()) == pytest.approx(1.0)
