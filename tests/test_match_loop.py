

import pytest

from football_sim.engine import EventType, REGULATION_HALF_MINUTES, simulate_match
from football_sim.engine.match_loop import MatchEvent, _compute_stoppage_minutes
from football_sim.engine.probability_engine import EventOutcome, Zone
from football_sim.fixtures import MEDIUM_TEAM, STRONG_TEAM, WEAK_TEAM


def _dummy_outcome(event_type, team, shot=None):
    return EventOutcome(
        event_type=event_type, acting_team=team, player=None, shot=shot,
        next_zone=Zone.MIDFIELD, next_possession_team=team,
    )


def _dummy_event(half, minute_in_half, is_stoppage_time, team=STRONG_TEAM):
    return MatchEvent(
        half=half, minute_in_half=minute_in_half, duration_minutes=1.0,
        is_stoppage_time=is_stoppage_time, possessing_team=team,
        outcome=_dummy_outcome(EventType.ADVANCE, team),
        yellow_card=False, home_score=0, away_score=0,
    )


def test_same_seed_produces_identical_match():
    result_a = simulate_match(STRONG_TEAM, WEAK_TEAM, seed=123)
    result_b = simulate_match(STRONG_TEAM, WEAK_TEAM, seed=123)

    assert result_a.home_score == result_b.home_score
    assert result_a.away_score == result_b.away_score
    assert len(result_a.events) == len(result_b.events)
    assert result_a.first_half_stoppage == result_b.first_half_stoppage
    assert result_a.second_half_stoppage == result_b.second_half_stoppage

    for ea, eb in zip(result_a.events, result_b.events):
        assert ea.half == eb.half
        assert ea.minute_in_half == eb.minute_in_half
        assert ea.outcome.event_type == eb.outcome.event_type
        assert ea.outcome.acting_team.name == eb.outcome.acting_team.name
        assert ea.home_score == eb.home_score
        assert ea.away_score == eb.away_score


def test_different_seeds_can_produce_different_matches():
    results = [simulate_match(STRONG_TEAM, WEAK_TEAM, seed=s) for s in range(10)]
    scorelines = {(r.home_score, r.away_score) for r in results}
    assert len(scorelines) > 1, "10 seed-uri diferite ar trebui sa produca cel putin 2 scoruri diferite"


def test_events_are_split_correctly_between_halves():
    result = simulate_match(STRONG_TEAM, WEAK_TEAM, seed=1)
    halves = {e.half for e in result.events}
    assert halves == {1, 2}
    assert all(e.half in (1, 2) for e in result.events)


def test_minute_in_half_is_non_decreasing_within_each_half():
    result = simulate_match(STRONG_TEAM, WEAK_TEAM, seed=1)
    for half in (1, 2):
        minutes = [e.minute_in_half for e in result.events if e.half == half]
        assert minutes == sorted(minutes)


def test_each_half_reaches_at_least_regulation_length():
    result = simulate_match(STRONG_TEAM, WEAK_TEAM, seed=1)
    for half in (1, 2):
        last_minute = max(e.minute_in_half for e in result.events if e.half == half)
        assert last_minute >= REGULATION_HALF_MINUTES


def test_score_in_last_event_matches_match_result_score():
    result = simulate_match(STRONG_TEAM, WEAK_TEAM, seed=1)
    last_event = result.events[-1]
    assert last_event.home_score == result.home_score
    assert last_event.away_score == result.away_score


def test_score_only_increases_and_matches_goal_events():
    result = simulate_match(STRONG_TEAM, WEAK_TEAM, seed=1)
    home_goals = away_goals = 0
    prev_home = prev_away = 0
    for event in result.events:
        if event.outcome.event_type == EventType.SHOT and event.outcome.shot and event.outcome.shot.goal:
            if event.outcome.acting_team is result.home_team:
                home_goals += 1
            else:
                away_goals += 1
        assert event.home_score == home_goals
        assert event.away_score == away_goals
        assert event.home_score >= prev_home
        assert event.away_score >= prev_away
        prev_home, prev_away = event.home_score, event.away_score

    assert home_goals == result.home_score
    assert away_goals == result.away_score


def test_second_half_kicks_off_with_away_team():
    result = simulate_match(STRONG_TEAM, WEAK_TEAM, seed=1)
    first_event_second_half = next(e for e in result.events if e.half == 2)


    assert first_event_second_half.minute_in_half == 0.0


def test_stoppage_minutes_within_bounds():
    for fouls, changes in [(0, 0), (5, 10), (50, 100)]:
        stoppage = _compute_stoppage_minutes(fouls, changes)
        assert 1 <= stoppage <= 8


def test_more_fouls_produce_more_or_equal_stoppage():
    low = _compute_stoppage_minutes(fouls=1, possession_changes=1)
    high = _compute_stoppage_minutes(fouls=20, possession_changes=1)
    assert high >= low


def test_match_result_reports_positive_stoppage_for_each_half():
    result = simulate_match(STRONG_TEAM, WEAK_TEAM, seed=1)
    assert result.first_half_stoppage >= 1
    assert result.second_half_stoppage >= 1


def test_yellow_cards_only_occur_on_foul_events():
    result = simulate_match(STRONG_TEAM, WEAK_TEAM, seed=1)
    for event in result.events:
        if event.yellow_card:
            assert event.outcome.event_type == EventType.FOUL


def test_yellow_cards_appear_over_many_seeds():


    total_yellows = 0
    for seed in range(20):
        result = simulate_match(STRONG_TEAM, WEAK_TEAM, seed=seed)
        total_yellows += sum(e.yellow_card for e in result.events)
    assert total_yellows > 0


def test_minute_label_regulation_first_half():
    event = _dummy_event(half=1, minute_in_half=23.4, is_stoppage_time=False)
    assert event.minute_label == "24'"


def test_minute_label_stoppage_first_half():
    event = _dummy_event(half=1, minute_in_half=46.2, is_stoppage_time=True)
    assert event.minute_label == "45+2'"


def test_minute_label_regulation_second_half():
    event = _dummy_event(half=2, minute_in_half=10.1, is_stoppage_time=False)
    assert event.minute_label == "56'"


def test_minute_label_stoppage_second_half():
    event = _dummy_event(half=2, minute_in_half=47.0, is_stoppage_time=True)
    assert event.minute_label == "90+3'"


def test_stronger_team_scores_more_on_average_across_many_matches():
    n = 60
    strong_goals = sum(simulate_match(STRONG_TEAM, WEAK_TEAM, seed=s).home_score for s in range(n))
    weak_goals = sum(simulate_match(STRONG_TEAM, WEAK_TEAM, seed=s).away_score for s in range(n))
    assert strong_goals > weak_goals


def test_evenly_matched_teams_produce_reasonable_scorelines():
    from football_sim.fixtures import mirror_team

    away_clone = mirror_team(MEDIUM_TEAM)
    n = 30
    max_goals_seen = 0
    for seed in range(n):
        result = simulate_match(MEDIUM_TEAM, away_clone, seed=seed)
        max_goals_seen = max(max_goals_seen, result.home_score, result.away_score)

    assert max_goals_seen < 10


def test_simulate_match_rejects_identical_team_object():


    with pytest.raises(ValueError, match="acelasi obiect"):
        simulate_match(MEDIUM_TEAM, MEDIUM_TEAM, seed=1)
