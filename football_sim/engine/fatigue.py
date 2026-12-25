"""How much a player fades, based on stamina and minutes played."""

from football_sim.engine.config import (
    FATIGUE_FULL_MATCH_MINUTES,
    MAX_PENALTY_HIGH_STAMINA,
    MAX_PENALTY_LOW_STAMINA,
)


def _max_penalty_for_stamina(stamina: int) -> float:
    fraction = (stamina - 1) / 19
    return MAX_PENALTY_LOW_STAMINA - (MAX_PENALTY_LOW_STAMINA - MAX_PENALTY_HIGH_STAMINA) * fraction


def fatigue_penalty(stamina: int, elapsed_minutes: float) -> float:
    progress = min(1.0, max(0.0, elapsed_minutes / FATIGUE_FULL_MATCH_MINUTES))
    return progress * _max_penalty_for_stamina(stamina)
