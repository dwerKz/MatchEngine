

import dataclasses
from dataclasses import dataclass

from football_sim.engine.config import (
    PRESSING_FATIGUE_FACTOR,
    TACTIC_MODIFIERS,
    RATING_CEILING,
    FATIGUE_TECHNICAL_FACTOR,
    TEAM_PENALTY_PER_MISSING,
    ZONE_PENALTY_PER_MISSING,
)
from football_sim.engine.fatigue import fatigue_penalty
from football_sim.models import (
    DefensiveLine,
    FormationType,
    Mentality,
    OutfieldAttributes,
    Player,
    Position,
    Pressing,
    Team,
    Tempo,
    Width,
)


DEFENSE_POSITIONS = {Position.CB, Position.LB, Position.RB, Position.LWB, Position.RWB}
MIDFIELD_POSITIONS = {Position.CDM, Position.CM, Position.CAM, Position.LM, Position.RM}
ATTACK_POSITIONS = {Position.LW, Position.RW, Position.ST}


DEFENSE_WEIGHTS = {"tackling": 0.35, "positioning": 0.30, "strength": 0.20, "speed": 0.15}


MIDFIELD_WEIGHTS = {"passing": 0.35, "vision": 0.25, "positioning": 0.20, "stamina": 0.20}


ATTACK_WEIGHTS = {"finishing": 0.40, "speed": 0.25, "positioning": 0.20, "vision": 0.15}


POSSESSION_WEIGHTS = {"passing": 0.6, "vision": 0.4}


def _weighted_score(
    attributes: OutfieldAttributes, weights: dict, fatigue_minutes: float = 0.0, intensity: float = 1.0
) -> float:

    penalty = intensity * fatigue_penalty(attributes.stamina, fatigue_minutes) if fatigue_minutes > 0 else 0.0
    total = 0.0
    for attr, weight in weights.items():
        value = getattr(attributes, attr)
        if penalty:
            factor = 1.0 if attr in ("speed", "stamina") else FATIGUE_TECHNICAL_FACTOR
            value = max(1.0, value - factor * penalty)
        total += value * weight
    return total


def _zone_players(team: Team, positions: set, excluded_names: frozenset = frozenset()) -> list[Player]:

    return [p for p in team.players if p.position in positions and p.name not in excluded_names]


FORMATION_MODIFIERS = {
    FormationType.F_442: {"attack": 1, "midfield": -2, "defense": 1},
    FormationType.F_433: {"attack": 2, "midfield": 2, "defense": -2},
    FormationType.F_4231: {"attack": 0, "midfield": 3, "defense": 0},
    FormationType.F_352: {"attack": -1, "midfield": 4, "defense": -3},
}


PRESSING_POSSESSION_MODIFIERS = {Pressing.LOW: -4, Pressing.MEDIUM: 0, Pressing.HIGH: 4}
MENTALITY_POSSESSION_MODIFIERS = {Mentality.DEFENSIVE: -3, Mentality.BALANCED: 0, Mentality.OFFENSIVE: 3}


def _clamp(value: float) -> float:
    return max(0.0, min(RATING_CEILING, value))


@dataclass(frozen=True)
class TeamRatings:
    attack: float
    midfield: float
    defense: float
    possession: float


EMPTY_ZONE_FALLBACK_SCORE = 4.0


def _average_score(
    players: list[Player], weights: dict, fatigue_minutes: float, entered_at: dict, intensity: float
) -> float:
    """Average zone score on a 0-100 scale; fatigue counts only the minutes each player has played."""
    scores = [
        _weighted_score(p.attributes, weights, fatigue_minutes - entered_at.get(p.name, 0.0), intensity)
        for p in players
    ]
    return sum(scores) / len(scores) * 5


def overall_score(
    attributes: OutfieldAttributes, minutes_played: float = 0.0, pressing: Pressing = Pressing.MEDIUM
) -> float:
    """All-round quality on the 1-20 attribute scale, after fatigue."""
    names = [f.name for f in dataclasses.fields(attributes)]
    weights = {name: 1 / len(names) for name in names}
    return _weighted_score(attributes, weights, minutes_played, PRESSING_FATIGUE_FACTOR[pressing])


def compute_team_ratings(
    team: Team,
    fatigue_minutes: float = 0.0,
    excluded_player_names: frozenset = frozenset(),
    entered_at: dict | None = None,
) -> TeamRatings:
    entered_at = entered_at or {}
    outfield = {p.position for p in team.players if p.position != Position.GK}
    zone_specs = {
        "attack": (ATTACK_POSITIONS, ATTACK_WEIGHTS),
        "midfield": (MIDFIELD_POSITIONS, MIDFIELD_WEIGHTS),
        "defense": (DEFENSE_POSITIONS, DEFENSE_WEIGHTS),
        "possession": (outfield, POSSESSION_WEIGHTS),
    }
    total_missing = sum(p.name in excluded_player_names for p in team.players)
    intensity = PRESSING_FATIGUE_FACTOR[team.tactics.pressing]

    ratings = {}
    for zone, (positions, weights) in zone_specs.items():
        # Possession measures technique, so it is not affected by fatigue.
        minutes = 0.0 if zone == "possession" else fatigue_minutes
        everyone = _zone_players(team, positions)
        present = _zone_players(team, positions, excluded_player_names)
        if present:
            score = _average_score(present, weights, minutes, entered_at, intensity)
            if len(present) < len(everyone):
                # Capped at the full-strength average: losing a weak player must not help.
                score = min(score, _average_score(everyone, weights, minutes, entered_at, intensity))
        else:
            score = EMPTY_ZONE_FALLBACK_SCORE * 5
        missing_here = 0 if zone == "possession" else len(everyone) - len(present)
        ratings[zone] = score - TEAM_PENALTY_PER_MISSING * total_missing - ZONE_PENALTY_PER_MISSING * missing_here

    tactics = team.tactics
    ratings_modifiers = [FORMATION_MODIFIERS[team.formation]] + [
        TACTIC_MODIFIERS[choice]
        for choice in (tactics.mentality, tactics.pressing, tactics.defensive_line, tactics.width, tactics.tempo)
    ]
    for modifiers in ratings_modifiers:
        for zone, value in modifiers.items():
            ratings[zone] += value
    ratings["possession"] += (
        PRESSING_POSSESSION_MODIFIERS[tactics.pressing] + MENTALITY_POSSESSION_MODIFIERS[tactics.mentality]
    )
    return TeamRatings(**{zone: _clamp(value) for zone, value in ratings.items()})
