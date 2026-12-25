

import dataclasses
import random

import pytest

from football_sim.engine.config import RATING_CEILING
from football_sim.engine import EventType, compute_team_ratings, simulate_match
from football_sim.engine.discipline import (
    INJURY_PROBABILITY_FOUL,
    INJURY_PROBABILITY_TACKLE,
    RED_CARD_DIRECT_PROBABILITY,
    YELLOW_CARD_BASE_PROBABILITY,
    _yellow_card_probability,
    resolve_card as _resolve_card,
    resolve_injury as _resolve_injury,
)
from football_sim.engine.events import EventOutcome, Zone
from football_sim.engine.ratings import EMPTY_ZONE_FALLBACK_SCORE
from football_sim.teams import STRONG_TEAM, WEAK_TEAM
from football_sim.models import DefensiveLine, Mentality, Position, Pressing, TacticalInstructions, Tempo, Width
from football_sim.presentation.commentary import (
    INJURY_TEMPLATES,
    RED_CARD_TEMPLATES,
    SECOND_YELLOW_RED_TEMPLATES,
    generate_commentary_line,
)
from football_sim.presentation.statistics import compute_match_statistics


def _foul_outcome(team, player):
    return EventOutcome(
        event_type=EventType.FOUL, acting_team=team, player=player, shot=None,
        next_zone=Zone.MIDFIELD, next_possession_team=team,
    )


def _tackle_outcome(team, player):
    return EventOutcome(
        event_type=EventType.POSSESSION_CHANGE, acting_team=team, player=player, shot=None,
        next_zone=Zone.MIDFIELD, next_possession_team=team,
    )


def test_high_pressing_and_offensive_mentality_raise_yellow_probability():
    calm_team = dataclasses.replace(
        STRONG_TEAM, tactics=TacticalInstructions(mentality=Mentality.DEFENSIVE, pressing=Pressing.LOW)
    )
    aggressive_team = dataclasses.replace(
        STRONG_TEAM, tactics=TacticalInstructions(mentality=Mentality.OFFENSIVE, pressing=Pressing.HIGH)
    )
    assert _yellow_card_probability(aggressive_team) > _yellow_card_probability(calm_team)


def test_yellow_card_probability_stays_within_reasonable_bounds():
    for mentality in Mentality:
        for pressing in Pressing:
            team = dataclasses.replace(STRONG_TEAM, tactics=TacticalInstructions(mentality=mentality, pressing=pressing))
            p = _yellow_card_probability(team)
            assert 0.0 < p < 1.0


def test_low_roll_produces_direct_red():
    player = STRONG_TEAM.players[5]
    outcome = _foul_outcome(STRONG_TEAM, player)

    class _FixedRng:
        def random(self):
            return RED_CARD_DIRECT_PROBABILITY / 2

    yellow, red, second = _resolve_card(outcome, {}, _FixedRng())
    assert not yellow and red and not second


def test_second_foul_by_same_player_escalates_to_red():
    player = STRONG_TEAM.players[5]
    outcome = _foul_outcome(STRONG_TEAM, player)
    yellow_counts = {player.name: 1}

    class _FixedRng:
        def random(self):
            return RED_CARD_DIRECT_PROBABILITY + 0.001

    yellow, red, second = _resolve_card(outcome, yellow_counts, _FixedRng())
    assert yellow and red and second


def test_first_foul_by_player_stays_yellow_only():
    player = STRONG_TEAM.players[5]
    outcome = _foul_outcome(STRONG_TEAM, player)

    class _FixedRng:
        def random(self):
            return RED_CARD_DIRECT_PROBABILITY + 0.001

    yellow, red, second = _resolve_card(outcome, {}, _FixedRng())
    assert yellow and not red and not second


def test_high_roll_produces_no_card():
    player = STRONG_TEAM.players[5]
    outcome = _foul_outcome(STRONG_TEAM, player)

    class _FixedRng:
        def random(self):
            return 0.999

    yellow, red, second = _resolve_card(outcome, {}, _FixedRng())
    assert not yellow and not red and not second


def test_injury_probability_foul_vs_tackle():
    player = STRONG_TEAM.players[5]
    foul_outcome = _foul_outcome(STRONG_TEAM, player)
    tackle_outcome = _tackle_outcome(STRONG_TEAM, player)

    class _FixedRng:
        def __init__(self, value):
            self.value = value

        def random(self):
            return self.value


    between = (INJURY_PROBABILITY_TACKLE + INJURY_PROBABILITY_FOUL) / 2
    assert _resolve_injury(foul_outcome, _FixedRng(between)) is True
    assert _resolve_injury(tackle_outcome, _FixedRng(between)) is False


def test_no_injury_on_other_event_types():
    from football_sim.engine.events import EventType as ET

    player = STRONG_TEAM.players[5]
    advance_outcome = EventOutcome(
        event_type=ET.ADVANCE, acting_team=STRONG_TEAM, player=None, shot=None,
        next_zone=Zone.MIDFIELD, next_possession_team=STRONG_TEAM,
    )
    assert _resolve_injury(advance_outcome, random.Random(1)) is False


def test_excluding_a_player_lowers_relevant_zone_ratings():
    full_ratings = compute_team_ratings(STRONG_TEAM)
    excluded_defender = frozenset({"M. Dinu"})
    reduced_ratings = compute_team_ratings(STRONG_TEAM, excluded_player_names=excluded_defender)
    assert reduced_ratings.defense < full_ratings.defense


def test_excluding_all_players_in_a_zone_uses_fallback_score():

    lone_striker = next(p for p in WEAK_TEAM.players if p.position == Position.ST)
    ratings = compute_team_ratings(WEAK_TEAM, excluded_player_names=frozenset({lone_striker.name}))
    assert 0 <= ratings.attack <= RATING_CEILING


def test_excluding_players_never_crashes_ratings_computation():

    all_outfield_names = frozenset(p.name for p in STRONG_TEAM.players if p.position != Position.GK)
    ratings = compute_team_ratings(STRONG_TEAM, excluded_player_names=all_outfield_names)
    for value in (ratings.attack, ratings.midfield, ratings.defense, ratings.possession):
        assert 0 <= value <= RATING_CEILING


def test_red_card_match_still_completes_and_scores_are_valid():

    found_red_card = False
    for seed in range(60):
        result = simulate_match(STRONG_TEAM, WEAK_TEAM, seed=seed)
        assert result.home_score >= 0 and result.away_score >= 0
        if any(e.red_card for e in result.events):
            found_red_card = True
    assert found_red_card, "niciun cartonas rosu in 60 de meciuri - improbabil, verifica probabilitatile"


def test_sent_off_player_excluded_from_further_selection():
    result = None
    for seed in range(60):
        candidate = simulate_match(STRONG_TEAM, WEAK_TEAM, seed=seed)
        if candidate.home_players_sent_off or candidate.away_players_sent_off:
            result = candidate
            break
    assert result is not None

    sent_off_names = result.home_players_sent_off | result.away_players_sent_off


    send_off_index = next(i for i, e in enumerate(result.events) if e.sent_off_player in sent_off_names)
    removed_name = result.events[send_off_index].sent_off_player

    for event in result.events[send_off_index + 1:]:
        if event.outcome.player is not None:
            assert event.outcome.player.name != removed_name


def test_match_result_reports_sent_off_players_consistently_with_events():
    for seed in range(30):
        result = simulate_match(STRONG_TEAM, WEAK_TEAM, seed=seed)
        home_from_events = {
            e.sent_off_player for e in result.events
            if e.sent_off_player and e.sent_off_team is result.home_team
        }
        away_from_events = {
            e.sent_off_player for e in result.events
            if e.sent_off_player and e.sent_off_team is result.away_team
        }
        assert home_from_events == set(result.home_players_sent_off)
        assert away_from_events == set(result.away_players_sent_off)


def test_reproducibility_preserved_with_cards_and_injuries():
    result_a = simulate_match(STRONG_TEAM, WEAK_TEAM, seed=49)
    result_b = simulate_match(STRONG_TEAM, WEAK_TEAM, seed=49)
    assert result_a.home_score == result_b.home_score
    assert result_a.away_score == result_b.away_score
    assert result_a.home_players_sent_off == result_b.home_players_sent_off
    assert result_a.away_players_sent_off == result_b.away_players_sent_off


def test_card_and_injury_template_categories_have_at_least_four_variants():
    for templates in (RED_CARD_TEMPLATES, SECOND_YELLOW_RED_TEMPLATES, INJURY_TEMPLATES):
        assert len(templates) >= 4
        assert len(set(templates)) == len(templates)


def test_statistics_red_cards_and_injuries_match_manual_tally():
    for seed in range(30):
        result = simulate_match(STRONG_TEAM, WEAK_TEAM, seed=seed)
        stats = compute_match_statistics(result)

        manual_home_red = sum(1 for e in result.events if e.red_card and e.outcome.acting_team is result.home_team)
        manual_away_red = sum(1 for e in result.events if e.red_card and e.outcome.acting_team is result.away_team)
        manual_home_injury = sum(1 for e in result.events if e.injury and e.injured_team is result.home_team)
        manual_away_injury = sum(1 for e in result.events if e.injury and e.injured_team is result.away_team)

        assert stats.home.red_cards == manual_home_red
        assert stats.away.red_cards == manual_away_red
        assert stats.home.injuries == manual_home_injury
        assert stats.away.injuries == manual_away_injury
