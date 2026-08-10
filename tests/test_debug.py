

import random

import pytest

from football_sim.cli import main
from football_sim.engine import EventType, MatchState, Zone, compute_effective_ratings, compute_team_ratings, decide_next_event, simulate_match
from football_sim.fixtures import STRONG_TEAM, WEAK_TEAM
from football_sim.presentation import find_first_goal, format_event_debug


def _sample_state(zone=Zone.ATTACK):
    home_ratings = compute_effective_ratings(compute_team_ratings(STRONG_TEAM), is_home=True, match_noise=0.0)
    away_ratings = compute_effective_ratings(compute_team_ratings(WEAK_TEAM), is_home=False, match_noise=0.0)
    return MatchState(zone=zone, possession_team=STRONG_TEAM, possession_ratings=home_ratings,
                       other_team=WEAK_TEAM, other_ratings=away_ratings)


def test_every_decision_carries_debug_info():
    state = _sample_state()
    rng = random.Random(1)
    for _ in range(50):
        outcome = decide_next_event(state, rng)
        assert outcome.debug is not None
        assert outcome.debug.chosen_event_type == outcome.event_type


def test_debug_probabilities_match_the_actual_distribution_over_1000_calls():
    from collections import Counter

    state = _sample_state()
    rng = random.Random(2)
    outcomes = [decide_next_event(state, rng) for _ in range(1000)]


    first_probs = outcomes[0].debug.event_probabilities
    assert sum(first_probs.values()) == pytest.approx(1.0)
    assert all(o.debug.event_probabilities == first_probs for o in outcomes)

    counts = Counter(o.event_type for o in outcomes)
    for event_type, expected_p in first_probs.items():
        observed_p = counts[event_type] / 1000
        assert observed_p == pytest.approx(expected_p, abs=0.05)


def test_shot_debug_fields_populated_only_for_shot_events():
    state = _sample_state()
    rng = random.Random(3)
    for _ in range(200):
        outcome = decide_next_event(state, rng)
        if outcome.event_type == EventType.SHOT:
            assert outcome.debug.shooter_finishing is not None
            assert outcome.debug.goalkeeper_reflexes is not None
            assert outcome.shot.on_target_probability is not None
        else:
            assert outcome.debug.shooter_finishing is None
            assert outcome.debug.goalkeeper_reflexes is None


def test_save_probability_only_set_when_shot_on_target():
    state = _sample_state()
    rng = random.Random(4)
    for _ in range(300):
        outcome = decide_next_event(state, rng)
        if outcome.event_type == EventType.SHOT:
            if outcome.shot.on_target:
                assert outcome.shot.save_probability is not None
            else:
                assert outcome.shot.save_probability is None


def test_format_event_debug_mentions_teams_and_chosen_event():
    result = simulate_match(STRONG_TEAM, WEAK_TEAM, seed=1)
    event = result.events[10]
    text = format_event_debug(event)

    assert event.minute_label in text
    assert STRONG_TEAM.name in text
    assert WEAK_TEAM.name in text
    assert event.outcome.event_type.value in text
    assert "<- ALES" in text


def test_format_event_debug_includes_shot_breakdown_for_shot_events():
    result = simulate_match(STRONG_TEAM, WEAK_TEAM, seed=1)
    shot_event = next(e for e in result.events if e.outcome.event_type == EventType.SHOT)
    text = format_event_debug(shot_event)

    assert "probabilitate pe poarta" in text
    if shot_event.outcome.shot.on_target:
        assert "probabilitate aparare portar" in text


def test_format_event_debug_probabilities_sum_to_roughly_100_percent():
    result = simulate_match(STRONG_TEAM, WEAK_TEAM, seed=2)
    event = result.events[5]
    total = sum(event.outcome.debug.event_probabilities.values())
    assert total == pytest.approx(1.0)


def test_find_first_goal_returns_a_goal_event():
    result = simulate_match(STRONG_TEAM, WEAK_TEAM, seed=1)
    goal_event = find_first_goal(result.events)
    assert goal_event is not None
    assert goal_event.outcome.shot.goal is True


def test_find_first_goal_returns_none_when_no_goals():


    result = simulate_match(STRONG_TEAM, WEAK_TEAM, seed=1)
    non_goal_events = [e for e in result.events if not (e.outcome.shot and e.outcome.shot.goal)]
    assert find_first_goal(non_goal_events) is None


def test_cli_debug_goal_shows_debug_section(capsys):
    main(["match", "--seed", "1", "--debug", "goal"])
    out = capsys.readouterr().out
    assert "=== DEBUG eveniment" in out
    assert "probabilitatile calculate" in out


def test_cli_debug_numeric_index_shows_that_specific_event(capsys):
    main(["match", "--seed", "7", "--debug", "0"])
    out = capsys.readouterr().out
    assert "=== DEBUG eveniment 1'" in out


def test_cli_debug_invalid_index_shows_friendly_message(capsys):
    main(["match", "--seed", "7", "--debug", "999999"])
    out = capsys.readouterr().out
    assert "nu s-a gasit eveniment" in out


def test_cli_without_debug_flag_shows_no_debug_section(capsys):
    main(["match", "--seed", "7"])
    out = capsys.readouterr().out
    assert "=== DEBUG" not in out
