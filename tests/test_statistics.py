

import pytest

from football_sim.engine import EventType, simulate_match
from football_sim.fixtures import MEDIUM_TEAM, STRONG_TEAM, WEAK_TEAM
from football_sim.presentation.statistics import compute_match_statistics


@pytest.mark.parametrize("seed", [1, 2, 3])
def test_possession_percentages_sum_to_100(seed):
    result = simulate_match(STRONG_TEAM, WEAK_TEAM, seed=seed)
    stats = compute_match_statistics(result)
    assert stats.home.possession_pct + stats.away.possession_pct == pytest.approx(100.0)


def test_possession_values_are_within_bounds():
    result = simulate_match(STRONG_TEAM, WEAK_TEAM, seed=1)
    stats = compute_match_statistics(result)
    assert 0 <= stats.home.possession_pct <= 100
    assert 0 <= stats.away.possession_pct <= 100


@pytest.mark.parametrize("seed", range(10))
def test_stats_goals_match_final_score(seed):
    result = simulate_match(STRONG_TEAM, WEAK_TEAM, seed=seed)
    stats = compute_match_statistics(result)
    assert stats.home.goals == result.home_score
    assert stats.away.goals == result.away_score


def test_counts_match_manual_tally_from_raw_events():
    result = simulate_match(STRONG_TEAM, WEAK_TEAM, seed=2)
    stats = compute_match_statistics(result)

    manual_home_shots = manual_away_shots = 0
    manual_home_on_target = manual_away_on_target = 0
    manual_home_corners = manual_away_corners = 0
    manual_home_fouls = manual_away_fouls = 0
    manual_home_yellow = manual_away_yellow = 0

    for event in result.events:
        outcome = event.outcome
        is_home = outcome.acting_team is result.home_team

        if outcome.event_type == EventType.SHOT:
            if is_home:
                manual_home_shots += 1
                manual_home_on_target += outcome.shot.on_target
            else:
                manual_away_shots += 1
                manual_away_on_target += outcome.shot.on_target
        elif outcome.event_type == EventType.CORNER:
            if is_home:
                manual_home_corners += 1
            else:
                manual_away_corners += 1
        elif outcome.event_type == EventType.FOUL:
            if is_home:
                manual_home_fouls += 1
                manual_home_yellow += event.yellow_card
            else:
                manual_away_fouls += 1
                manual_away_yellow += event.yellow_card

    assert stats.home.shots == manual_home_shots
    assert stats.away.shots == manual_away_shots
    assert stats.home.shots_on_target == manual_home_on_target
    assert stats.away.shots_on_target == manual_away_on_target
    assert stats.home.corners == manual_home_corners
    assert stats.away.corners == manual_away_corners
    assert stats.home.fouls == manual_home_fouls
    assert stats.away.fouls == manual_away_fouls
    assert stats.home.yellow_cards == manual_home_yellow
    assert stats.away.yellow_cards == manual_away_yellow


def test_shots_on_target_never_exceed_total_shots():
    for seed in range(15):
        result = simulate_match(STRONG_TEAM, WEAK_TEAM, seed=seed)
        stats = compute_match_statistics(result)
        assert stats.home.shots_on_target <= stats.home.shots
        assert stats.away.shots_on_target <= stats.away.shots
        assert stats.home.goals <= stats.home.shots_on_target
        assert stats.away.goals <= stats.away.shots_on_target


def test_stronger_team_dominates_shots_much_more_than_possession():


    n = 60
    home_possession_minutes = away_possession_minutes = 0.0
    home_shots_total = away_shots_total = 0

    for seed in range(n):
        result = simulate_match(STRONG_TEAM, WEAK_TEAM, seed=seed)
        stats = compute_match_statistics(result)
        for event in result.events:
            if event.possessing_team is result.home_team:
                home_possession_minutes += event.duration_minutes
            else:
                away_possession_minutes += event.duration_minutes
        home_shots_total += stats.home.shots
        away_shots_total += stats.away.shots

    total_possession = home_possession_minutes + away_possession_minutes
    home_possession_pct = 100 * home_possession_minutes / total_possession


    assert 51.0 < home_possession_pct < 60.0

    assert home_shots_total > away_shots_total * 2


def test_team_name_fields_match_teams():
    result = simulate_match(STRONG_TEAM, WEAK_TEAM, seed=1)
    stats = compute_match_statistics(result)
    assert stats.home.team_name == STRONG_TEAM.name
    assert stats.away.team_name == WEAK_TEAM.name
