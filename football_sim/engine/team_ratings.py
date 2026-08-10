

from dataclasses import dataclass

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
)


DEFENSE_POSITIONS = {Position.CB, Position.LB, Position.RB, Position.LWB, Position.RWB}
MIDFIELD_POSITIONS = {Position.CDM, Position.CM, Position.CAM, Position.LM, Position.RM}
ATTACK_POSITIONS = {Position.LW, Position.RW, Position.ST}


DEFENSE_WEIGHTS = {"tackling": 0.35, "positioning": 0.30, "strength": 0.20, "speed": 0.15}


MIDFIELD_WEIGHTS = {"passing": 0.35, "vision": 0.25, "positioning": 0.20, "stamina": 0.20}


ATTACK_WEIGHTS = {"finishing": 0.40, "speed": 0.25, "positioning": 0.20, "vision": 0.15}


POSSESSION_WEIGHTS = {"passing": 0.6, "vision": 0.4}


def _weighted_score(attributes: OutfieldAttributes, weights: dict, fatigue_minutes: float = 0.0) -> float:

    total = 0.0
    for attr, weight in weights.items():
        value = getattr(attributes, attr)
        if fatigue_minutes > 0 and attr in ("speed", "stamina"):
            value = max(1.0, value - fatigue_penalty(attributes.stamina, fatigue_minutes))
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


MENTALITY_MODIFIERS = {
    Mentality.DEFENSIVE: {"attack": -8, "midfield": -2, "defense": 8},
    Mentality.BALANCED: {"attack": 0, "midfield": 0, "defense": 0},
    Mentality.OFFENSIVE: {"attack": 8, "midfield": 2, "defense": -8},
}


PRESSING_MODIFIERS = {
    Pressing.LOW: {"attack": -2, "midfield": -2, "defense": 3},
    Pressing.MEDIUM: {"attack": 0, "midfield": 0, "defense": 0},
    Pressing.HIGH: {"attack": 2, "midfield": 3, "defense": -3},
}


DEFENSIVE_LINE_MODIFIERS = {
    DefensiveLine.LOW: {"attack": -2, "defense": 2},
    DefensiveLine.MEDIUM: {"attack": 0, "defense": 0},
    DefensiveLine.HIGH: {"attack": 2, "defense": -2},
}


TEMPO_POSSESSION_MODIFIERS = {Tempo.SLOW: 5, Tempo.NORMAL: 0, Tempo.FAST: -5}
PRESSING_POSSESSION_MODIFIERS = {Pressing.LOW: -4, Pressing.MEDIUM: 0, Pressing.HIGH: 4}
MENTALITY_POSSESSION_MODIFIERS = {Mentality.DEFENSIVE: -3, Mentality.BALANCED: 0, Mentality.OFFENSIVE: 3}


def _clamp(value: float) -> float:
    return max(0.0, min(100.0, value))


@dataclass(frozen=True)
class TeamRatings:
    attack: float
    midfield: float
    defense: float
    possession: float


EMPTY_ZONE_FALLBACK_SCORE = 4.0


def compute_team_ratings(
    team: Team, fatigue_minutes: float = 0.0, excluded_player_names: frozenset = frozenset()
) -> TeamRatings:


    zone_specs = {
        "attack": (ATTACK_POSITIONS, ATTACK_WEIGHTS),
        "midfield": (MIDFIELD_POSITIONS, MIDFIELD_WEIGHTS),
        "defense": (DEFENSE_POSITIONS, DEFENSE_WEIGHTS),
    }

    raw = {}
    for zone, (positions, weights) in zone_specs.items():
        players = _zone_players(team, positions, excluded_player_names)
        if not players:
            raw[zone] = EMPTY_ZONE_FALLBACK_SCORE * 5
            continue
        scores = [_weighted_score(p.attributes, weights, fatigue_minutes) for p in players]
        raw[zone] = (sum(scores) / len(scores)) * 5

    formation_mod = FORMATION_MODIFIERS[team.formation]
    mentality_mod = MENTALITY_MODIFIERS[team.tactics.mentality]
    pressing_mod = PRESSING_MODIFIERS[team.tactics.pressing]
    line_mod = DEFENSIVE_LINE_MODIFIERS[team.tactics.defensive_line]

    attack = (
        raw["attack"] + formation_mod["attack"] + mentality_mod["attack"]
        + pressing_mod["attack"] + line_mod["attack"]
    )
    midfield = (
        raw["midfield"] + formation_mod["midfield"] + mentality_mod["midfield"]
        + pressing_mod["midfield"]
    )
    defense = (
        raw["defense"] + formation_mod["defense"] + mentality_mod["defense"]
        + pressing_mod["defense"] + line_mod["defense"]
    )

    outfield_players = [
        p for p in team.players if p.position != Position.GK and p.name not in excluded_player_names
    ]
    if outfield_players:
        possession_scores = [_weighted_score(p.attributes, POSSESSION_WEIGHTS) for p in outfield_players]
        raw_possession = (sum(possession_scores) / len(possession_scores)) * 5
    else:
        raw_possession = EMPTY_ZONE_FALLBACK_SCORE * 5
    possession = (
        raw_possession
        + TEMPO_POSSESSION_MODIFIERS[team.tactics.tempo]
        + PRESSING_POSSESSION_MODIFIERS[team.tactics.pressing]
        + MENTALITY_POSSESSION_MODIFIERS[team.tactics.mentality]
    )

    return TeamRatings(
        attack=_clamp(attack),
        midfield=_clamp(midfield),
        defense=_clamp(defense),
        possession=_clamp(possession),
    )
