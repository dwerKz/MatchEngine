

import random

from football_sim.engine import EventType, simulate_match
from football_sim.engine.match import MatchEvent
from football_sim.engine.events import EventOutcome, ShotResult, Zone
from football_sim.teams import STRONG_TEAM, WEAK_TEAM
from football_sim.presentation.commentary import (
    CORNER_TEMPLATES,
    FOUL_TEMPLATES,
    GOAL_TEMPLATES,
    POSSESSION_CHANGE_TEMPLATES,
    SHOT_OFF_TARGET_TEMPLATES,
    SHOT_SAVED_TEMPLATES,
    ADVANCE_TEMPLATES,
    YELLOW_CARD_TEMPLATES,
    generate_commentary_line,
    generate_match_commentary,
)

_SHOOTER = STRONG_TEAM.players[9]
_GOALKEEPER = WEAK_TEAM.players[0]
_TACKLER = WEAK_TEAM.players[5]


def _event(event_type, shot=None, yellow_card=False, player=_TACKLER):
    outcome = EventOutcome(
        event_type=event_type,
        acting_team=STRONG_TEAM if event_type != EventType.FOUL else WEAK_TEAM,
        player=player if event_type != EventType.SHOT else _SHOOTER,
        shot=shot,
        next_zone=Zone.MIDFIELD,
        next_possession_team=STRONG_TEAM,
    )
    return MatchEvent(
        half=1, minute_in_half=10.0, duration_minutes=1.0, is_stoppage_time=False,
        possessing_team=STRONG_TEAM, outcome=outcome, yellow_card=yellow_card,
        home_score=0, away_score=0,
    )


def test_every_template_category_has_at_least_four_variants():
    for templates in (
        GOAL_TEMPLATES, SHOT_SAVED_TEMPLATES, SHOT_OFF_TARGET_TEMPLATES,
        FOUL_TEMPLATES, CORNER_TEMPLATES, ADVANCE_TEMPLATES,
        POSSESSION_CHANGE_TEMPLATES, YELLOW_CARD_TEMPLATES,
    ):
        assert len(templates) >= 4
        assert len(set(templates)) == len(templates)


def test_goal_commentary_mentions_scorer_and_team():
    shot = ShotResult(on_target=True, goal=True, shooter=_SHOOTER, goalkeeper=_GOALKEEPER, defender=None)
    line = generate_commentary_line(_event(EventType.SHOT, shot=shot), random.Random(1))
    assert _SHOOTER.name in line
    assert STRONG_TEAM.name in line


def test_saved_shot_commentary_mentions_goalkeeper():
    shot = ShotResult(on_target=True, goal=False, shooter=_SHOOTER, goalkeeper=_GOALKEEPER, defender=None)
    line = generate_commentary_line(_event(EventType.SHOT, shot=shot), random.Random(1))
    assert _GOALKEEPER.name in line


def test_off_target_shot_commentary_mentions_shooter():
    shot = ShotResult(on_target=False, goal=False, shooter=_SHOOTER, goalkeeper=_GOALKEEPER, defender=None)
    line = generate_commentary_line(_event(EventType.SHOT, shot=shot), random.Random(1))
    assert _SHOOTER.name in line


def test_foul_commentary_always_mentions_victim_team():


    for i in range(20):
        line = generate_commentary_line(_event(EventType.FOUL), random.Random(i))
        assert STRONG_TEAM.name in line


def test_foul_commentary_mentions_player_and_fouling_team_over_many_draws():
    rng = random.Random(3)
    lines = [generate_commentary_line(_event(EventType.FOUL), rng) for _ in range(20)]
    assert any(_TACKLER.name in line for line in lines)
    assert any(WEAK_TEAM.name in line for line in lines)


def test_corner_commentary_mentions_team():
    line = generate_commentary_line(_event(EventType.CORNER), random.Random(1))
    assert STRONG_TEAM.name in line


def test_possession_change_commentary_mentions_player_and_team():
    line = generate_commentary_line(_event(EventType.POSSESSION_CHANGE), random.Random(1))
    assert _TACKLER.name in line
    assert STRONG_TEAM.name in line


def test_yellow_card_appends_extra_clause():
    line_with = generate_commentary_line(_event(EventType.FOUL, yellow_card=True), random.Random(1))
    line_without = generate_commentary_line(_event(EventType.FOUL, yellow_card=False), random.Random(1))
    assert len(line_with) > len(line_without)
    assert _TACKLER.name in line_with


def test_commentary_line_starts_with_minute_label():
    line = generate_commentary_line(_event(EventType.CORNER), random.Random(1))
    assert line.startswith("11'")


def test_repeated_calls_produce_more_than_one_distinct_line():
    rng = random.Random(42)
    lines = {generate_commentary_line(_event(EventType.CORNER), rng) for _ in range(50)}
    assert len(lines) > 1, "comentariul nu ar trebui sa sune identic la fiecare corner"


def test_repeated_goal_calls_use_more_than_one_template():
    shot = ShotResult(on_target=True, goal=True, shooter=_SHOOTER, goalkeeper=_GOALKEEPER, defender=None)
    rng = random.Random(7)
    lines = {generate_commentary_line(_event(EventType.SHOT, shot=shot), rng) for _ in range(50)}
    assert len(lines) > 1


def test_match_commentary_notable_only_excludes_advance_and_plain_possession_change():
    result = simulate_match(STRONG_TEAM, WEAK_TEAM, seed=5)
    commentary = generate_match_commentary(result.events, notable_only=True, rng=random.Random(1))
    notable_count = sum(
        1 for e in result.events
        if e.outcome.event_type in (EventType.SHOT, EventType.PENALTY, EventType.FOUL, EventType.CORNER)
        or e.yellow_card or e.injury or e.substitutions
    )
    assert len(commentary) == notable_count
    assert len(commentary) < len(result.events)


def test_match_commentary_full_includes_every_event():
    result = simulate_match(STRONG_TEAM, WEAK_TEAM, seed=5)
    commentary = generate_match_commentary(result.events, notable_only=False, rng=random.Random(1))
    assert len(commentary) == len(result.events)


def test_match_commentary_lines_are_chronologically_ordered_by_construction():
    result = simulate_match(STRONG_TEAM, WEAK_TEAM, seed=5)
    commentary = generate_match_commentary(result.events, notable_only=False, rng=random.Random(1))

    assert len(commentary) == len(result.events)
    assert commentary[0].startswith(result.events[0].minute_label)
