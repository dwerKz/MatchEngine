

import pytest

from football_sim.engine import EventType, TacticChange, simulate_match
from football_sim.engine.match_loop import _active_tactics
from football_sim.fixtures import STRONG_TEAM, WEAK_TEAM
from football_sim.models import DefensiveLine, Mentality, Pressing, TacticalInstructions, Tempo, Width


OFFENSIVE = TacticalInstructions(mentality=Mentality.OFFENSIVE, pressing=Pressing.HIGH)
DEFENSIVE = TacticalInstructions(mentality=Mentality.DEFENSIVE, pressing=Pressing.LOW)


def test_no_changes_keeps_base_tactics():
    assert _active_tactics(DEFENSIVE, [], total_elapsed=70.0) == DEFENSIVE


def test_change_not_yet_reached_keeps_base_tactics():
    change = TacticChange(minute=60.0, side="home", tactics=OFFENSIVE)
    assert _active_tactics(DEFENSIVE, [change], total_elapsed=59.9) == DEFENSIVE


def test_change_reached_applies_new_tactics():
    change = TacticChange(minute=60.0, side="home", tactics=OFFENSIVE)
    assert _active_tactics(DEFENSIVE, [change], total_elapsed=60.0) == OFFENSIVE
    assert _active_tactics(DEFENSIVE, [change], total_elapsed=75.0) == OFFENSIVE


def test_multiple_changes_uses_latest_applicable():
    early_change = TacticChange(minute=30.0, side="home", tactics=OFFENSIVE)
    late_change = TacticChange(minute=70.0, side="home", tactics=DEFENSIVE)
    changes = [early_change, late_change]

    assert _active_tactics(TacticalInstructions(), changes, total_elapsed=10.0) == TacticalInstructions()
    assert _active_tactics(TacticalInstructions(), changes, total_elapsed=45.0) == OFFENSIVE
    assert _active_tactics(TacticalInstructions(), changes, total_elapsed=80.0) == DEFENSIVE


def test_invalid_side_raises():
    with pytest.raises(ValueError, match="side"):
        TacticChange(minute=10.0, side="both", tactics=OFFENSIVE)


def test_tactic_change_shifts_attack_rating_after_its_minute():


    change = TacticChange(minute=60.0, side="away", tactics=OFFENSIVE)
    result = simulate_match(STRONG_TEAM, WEAK_TEAM, seed=3, tactic_changes=[change])

    def _weak_attack(event):
        debug = event.outcome.debug
        if debug.possession_team_name == WEAK_TEAM.name:
            return debug.possession_ratings.attack
        if debug.other_team_name == WEAK_TEAM.name:
            return debug.other_ratings.attack
        return None

    before = [
        v for e in result.events
        if e.half == 1 and e.minute_in_half < 30 and (v := _weak_attack(e)) is not None
    ]
    after = [
        v for e in result.events
        if e.half == 2 and e.minute_in_half > 20 and (v := _weak_attack(e)) is not None
    ]
    assert before and after


    assert sum(after) / len(after) > sum(before) / len(before)


def test_match_with_tactic_changes_still_reproducible_with_seed():
    change = TacticChange(minute=50.0, side="home", tactics=DEFENSIVE)
    result_a = simulate_match(STRONG_TEAM, WEAK_TEAM, seed=8, tactic_changes=[change])
    result_b = simulate_match(STRONG_TEAM, WEAK_TEAM, seed=8, tactic_changes=[change])
    assert result_a.home_score == result_b.home_score
    assert result_a.away_score == result_b.away_score


def test_no_tactic_changes_behaves_like_none_argument():
    result_a = simulate_match(STRONG_TEAM, WEAK_TEAM, seed=4, tactic_changes=[])
    result_b = simulate_match(STRONG_TEAM, WEAK_TEAM, seed=4, tactic_changes=None)
    assert result_a.home_score == result_b.home_score
    assert result_a.away_score == result_b.away_score


def test_tactic_change_does_not_break_simulation_across_seeds():
    change_home = TacticChange(minute=60.0, side="home", tactics=OFFENSIVE)
    change_away = TacticChange(minute=70.0, side="away", tactics=DEFENSIVE)
    for seed in range(5):
        result = simulate_match(STRONG_TEAM, WEAK_TEAM, seed=seed, tactic_changes=[change_home, change_away])
        assert result.home_score >= 0 and result.away_score >= 0
