"""Cards and injuries."""

import random

from football_sim.engine.config import (
    BOOKED_PLAYER_CAUTION,
    INJURY_PROBABILITY_FOUL,
    INJURY_PROBABILITY_TACKLE,
    RED_CARD_DIRECT_PROBABILITY,
    YELLOW_CARD_BASE_PROBABILITY,
    YELLOW_CARD_MENTALITY_MODIFIER,
    YELLOW_CARD_PRESSING_MODIFIER,
)
from football_sim.engine.events import EventOutcome, EventType
from football_sim.models import Mentality, Pressing, Team


def _yellow_card_probability(fouling_team: Team) -> float:
    p = (
        YELLOW_CARD_BASE_PROBABILITY
        + YELLOW_CARD_PRESSING_MODIFIER[fouling_team.tactics.pressing]
        + YELLOW_CARD_MENTALITY_MODIFIER[fouling_team.tactics.mentality]
    )
    return max(0.01, min(0.5, p))


def resolve_card(
    outcome: EventOutcome, yellow_counts: dict, rng: random.Random, fouling_team: Team | None = None
) -> tuple[bool, bool, bool]:
    p_yellow = _yellow_card_probability(fouling_team or outcome.acting_team)
    already_carded = yellow_counts.get(outcome.player.name, 0) >= 1
    if already_carded:
        p_yellow *= BOOKED_PLAYER_CAUTION
    roll = rng.random()

    if roll < RED_CARD_DIRECT_PROBABILITY:
        return False, True, False

    if roll < RED_CARD_DIRECT_PROBABILITY + p_yellow:
        return True, already_carded, already_carded

    return False, False, False


def resolve_injury(outcome: EventOutcome, rng: random.Random) -> bool:
    if outcome.event_type == EventType.FOUL:
        return rng.random() < INJURY_PROBABILITY_FOUL
    if outcome.event_type == EventType.POSSESSION_CHANGE:
        return rng.random() < INJURY_PROBABILITY_TACKLE
    return False
