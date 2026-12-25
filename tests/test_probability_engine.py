

import random
from collections import Counter

import pytest

from football_sim.engine.config import RATING_CEILING
from football_sim.engine import (
    EventType,
    MatchState,
    Zone,
    compute_effective_ratings,
    compute_team_ratings,
    decide_next_event,
    generate_match_noise,
    sigmoid,
)
from football_sim.engine.events import (
    HOME_ADVANTAGE_BONUS,
    _event_probabilities,
    _flip_zone,
    _next_state,
)
from football_sim.engine.ratings import TeamRatings
from football_sim.teams import MEDIUM_TEAM, STRONG_TEAM, WEAK_TEAM


def _state(zone, poss_team, poss_ratings, other_team, other_ratings):
    return MatchState(
        zone=zone,
        possession_team=poss_team,
        possession_ratings=poss_ratings,
        other_team=other_team,
        other_ratings=other_ratings,
    )


STRONG_RATINGS = compute_team_ratings(STRONG_TEAM)
WEAK_RATINGS = compute_team_ratings(WEAK_TEAM)
MEDIUM_RATINGS = compute_team_ratings(MEDIUM_TEAM)


def test_sigmoid_at_zero_is_half():
    assert sigmoid(0) == pytest.approx(0.5)


def test_sigmoid_never_reaches_zero_or_one():


    assert 0.0 < sigmoid(-100) < 0.01
    assert 0.99 < sigmoid(100) < 1.0


def test_sigmoid_is_monotonic():
    assert sigmoid(-10) < sigmoid(0) < sigmoid(10) < sigmoid(50)


@pytest.mark.parametrize("zone", list(Zone))
@pytest.mark.parametrize(
    "poss_ratings,other_ratings",
    [(STRONG_RATINGS, WEAK_RATINGS), (WEAK_RATINGS, STRONG_RATINGS), (MEDIUM_RATINGS, MEDIUM_RATINGS)],
)
def test_event_probabilities_sum_to_one(zone, poss_ratings, other_ratings):
    state = _state(zone, STRONG_TEAM, poss_ratings, WEAK_TEAM, other_ratings)
    probs = _event_probabilities(state)
    assert sum(probs.values()) == pytest.approx(1.0)
    assert all(p >= 0 for p in probs.values())


def test_corner_only_possible_in_attack_zone():
    for zone in (Zone.DEFENSE, Zone.MIDFIELD):
        state = _state(zone, STRONG_TEAM, STRONG_RATINGS, WEAK_TEAM, WEAK_RATINGS)
        assert EventType.CORNER not in _event_probabilities(state)

    state = _state(Zone.ATTACK, STRONG_TEAM, STRONG_RATINGS, WEAK_TEAM, WEAK_RATINGS)
    assert EventType.CORNER in _event_probabilities(state)


def test_advance_not_possible_in_attack_zone():
    state = _state(Zone.ATTACK, STRONG_TEAM, STRONG_RATINGS, WEAK_TEAM, WEAK_RATINGS)
    assert EventType.ADVANCE not in _event_probabilities(state)


def test_flip_zone_mirrors_attack_and_defense_but_not_midfield():
    assert _flip_zone(Zone.ATTACK) == Zone.DEFENSE
    assert _flip_zone(Zone.DEFENSE) == Zone.ATTACK
    assert _flip_zone(Zone.MIDFIELD) == Zone.MIDFIELD


def test_advance_progresses_zone_and_keeps_possession():
    state = _state(Zone.DEFENSE, STRONG_TEAM, STRONG_RATINGS, WEAK_TEAM, WEAK_RATINGS)
    zone, team = _next_state(state, EventType.ADVANCE, None)
    assert zone == Zone.MIDFIELD
    assert team is STRONG_TEAM

    state = _state(Zone.MIDFIELD, STRONG_TEAM, STRONG_RATINGS, WEAK_TEAM, WEAK_RATINGS)
    zone, team = _next_state(state, EventType.ADVANCE, None)
    assert zone == Zone.ATTACK
    assert team is STRONG_TEAM


def test_foul_keeps_zone_and_possession():
    state = _state(Zone.MIDFIELD, STRONG_TEAM, STRONG_RATINGS, WEAK_TEAM, WEAK_RATINGS)
    zone, team = _next_state(state, EventType.FOUL, None)
    assert zone == Zone.MIDFIELD
    assert team is STRONG_TEAM


def test_corner_stays_in_attack_with_same_team():
    state = _state(Zone.ATTACK, STRONG_TEAM, STRONG_RATINGS, WEAK_TEAM, WEAK_RATINGS)
    zone, team = _next_state(state, EventType.CORNER, None)
    assert zone == Zone.ATTACK
    assert team is STRONG_TEAM


def test_possession_change_flips_zone_and_team():
    state = _state(Zone.ATTACK, STRONG_TEAM, STRONG_RATINGS, WEAK_TEAM, WEAK_RATINGS)
    zone, team = _next_state(state, EventType.POSSESSION_CHANGE, None)
    assert zone == Zone.DEFENSE
    assert team is WEAK_TEAM


def test_home_advantage_shifts_ratings_by_fixed_bonus():
    base = TeamRatings(attack=50, midfield=50, defense=50, possession=50)
    home = compute_effective_ratings(base, is_home=True, match_noise=0.0)
    away = compute_effective_ratings(base, is_home=False, match_noise=0.0)
    assert home.attack - away.attack == pytest.approx(HOME_ADVANTAGE_BONUS)


def test_effective_ratings_clamp_at_the_ceiling():
    base = TeamRatings(attack=149, midfield=149, defense=149, possession=149)
    ratings = compute_effective_ratings(base, is_home=True, match_noise=10.0)
    assert ratings.attack == RATING_CEILING


def test_match_noise_is_reproducible_with_same_seed():
    rng1 = random.Random(123)
    rng2 = random.Random(123)
    assert generate_match_noise(rng1) == generate_match_noise(rng2)


def test_distribution_over_1000_calls_matches_expected_probabilities():
    state = _state(Zone.ATTACK, STRONG_TEAM, STRONG_RATINGS, WEAK_TEAM, WEAK_RATINGS)
    expected = _event_probabilities(state)

    rng = random.Random(2024)
    counts = Counter(decide_next_event(state, rng).event_type for _ in range(1000))
    observed = {event: counts[event] / 1000 for event in expected}

    for event, expected_p in expected.items():
        assert observed[event] == pytest.approx(expected_p, abs=0.05), (
            f"{event}: asteptat ~{expected_p:.2f}, observat {observed[event]:.2f}"
        )


def test_strong_attack_produces_more_shots_than_weak_attack():
    strong_state = _state(Zone.ATTACK, STRONG_TEAM, STRONG_RATINGS, WEAK_TEAM, WEAK_RATINGS)
    weak_state = _state(Zone.ATTACK, WEAK_TEAM, WEAK_RATINGS, STRONG_TEAM, STRONG_RATINGS)

    rng = random.Random(99)
    strong_shots = sum(
        decide_next_event(strong_state, rng).event_type == EventType.SHOT for _ in range(1000)
    )
    weak_shots = sum(
        decide_next_event(weak_state, rng).event_type == EventType.SHOT for _ in range(1000)
    )
    assert strong_shots > weak_shots


def test_shooter_selection_favors_higher_finishing():
    state = _state(Zone.ATTACK, STRONG_TEAM, STRONG_RATINGS, WEAK_TEAM, WEAK_RATINGS)
    rng = random.Random(7)

    shooters = Counter()
    for _ in range(3000):
        outcome = decide_next_event(state, rng)
        if outcome.event_type == EventType.SHOT:
            shooters[outcome.player.name] += 1


    assert shooters["V. Marin"] == max(shooters.values())


def test_elite_finisher_scores_more_than_weak_finisher_against_same_defense():


    from football_sim.engine.events import _resolve_shot

    state = _state(Zone.ATTACK, STRONG_TEAM, STRONG_RATINGS, WEAK_TEAM, WEAK_RATINGS)
    elite_shooter = next(p for p in STRONG_TEAM.players if p.name == "V. Marin")
    weak_shooter = next(p for p in STRONG_TEAM.players if p.name == "R. Toma")

    rng = random.Random(5)
    elite_goals = sum(_resolve_shot(state, elite_shooter, rng).goal for _ in range(1000))
    weak_goals = sum(_resolve_shot(state, weak_shooter, rng).goal for _ in range(1000))
    assert elite_goals > weak_goals
