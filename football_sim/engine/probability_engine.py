

import math
import random
from dataclasses import dataclass
from enum import Enum

from football_sim.engine.team_ratings import (
    ATTACK_POSITIONS,
    DEFENSE_POSITIONS,
    MIDFIELD_POSITIONS,
    TeamRatings,
)
from football_sim.models import Player, Position, Team


def _clamp(value: float) -> float:
    return max(0.0, min(100.0, value))


SIGMOID_STEEPNESS = 0.05


def sigmoid(diff: float, steepness: float = SIGMOID_STEEPNESS) -> float:
    return 1.0 / (1.0 + math.exp(-steepness * diff))


def _scaled_sigmoid(diff: float, low: float, high: float, steepness: float = SIGMOID_STEEPNESS) -> float:

    return low + (high - low) * sigmoid(diff, steepness)


HOME_ADVANTAGE_BONUS = 8.0
MATCH_NOISE_STD_DEV = 4.0


def generate_match_noise(rng: random.Random) -> float:

    return rng.gauss(0.0, MATCH_NOISE_STD_DEV)


def compute_effective_ratings(base: TeamRatings, is_home: bool, match_noise: float) -> TeamRatings:

    shift = (HOME_ADVANTAGE_BONUS if is_home else 0.0) + match_noise
    return TeamRatings(
        attack=_clamp(base.attack + shift),
        midfield=_clamp(base.midfield + shift),
        defense=_clamp(base.defense + shift),
        possession=_clamp(base.possession + shift),
    )


class Zone(str, Enum):


    DEFENSE = "aparare"
    MIDFIELD = "mijloc"
    ATTACK = "atac"


class EventType(str, Enum):
    POSSESSION_CHANGE = "schimbare_posesie"
    ADVANCE = "avans"
    SHOT = "sut"
    FOUL = "faul"
    CORNER = "corner"


@dataclass(frozen=True)
class MatchState:
    zone: Zone
    possession_team: Team
    possession_ratings: TeamRatings
    other_team: Team
    other_ratings: TeamRatings


    possession_removed: frozenset = frozenset()
    other_removed: frozenset = frozenset()


@dataclass(frozen=True)
class ShotResult:
    on_target: bool
    goal: bool
    shooter: Player
    goalkeeper: Player
    defender: Player | None
    on_target_probability: float = 0.5
    save_probability: float | None = None


@dataclass(frozen=True)
class EventDebugInfo:


    zone: Zone
    possession_team_name: str
    other_team_name: str
    possession_ratings: TeamRatings
    other_ratings: TeamRatings
    event_probabilities: dict[EventType, float]
    chosen_event_type: EventType

    shooter_finishing: int | None = None
    defender_positioning: int | None = None
    goalkeeper_reflexes: int | None = None


@dataclass(frozen=True)
class EventOutcome:
    event_type: EventType
    acting_team: Team
    player: Player | None
    shot: ShotResult | None
    next_zone: Zone
    next_possession_team: Team
    debug: "EventDebugInfo | None" = None


def _select_weighted(players: list[Player], attribute: str, rng: random.Random) -> Player:
    weights = [getattr(p.attributes, attribute) for p in players]
    return rng.choices(players, weights=weights, k=1)[0]


def _eligible_players(team: Team, positions: set, removed: frozenset) -> list[Player]:

    pool = [p for p in team.players if p.position in positions and p.name not in removed]
    if pool:
        return pool
    return [p for p in team.players if p.position != Position.GK and p.name not in removed]


SHOOTER_POOL_BY_ZONE = {
    Zone.MIDFIELD: MIDFIELD_POSITIONS,
    Zone.ATTACK: ATTACK_POSITIONS,
}


DEFENDING_POOL_BY_ZONE = {
    Zone.DEFENSE: MIDFIELD_POSITIONS | ATTACK_POSITIONS,
    Zone.MIDFIELD: MIDFIELD_POSITIONS,
    Zone.ATTACK: DEFENSE_POSITIONS | MIDFIELD_POSITIONS,
}


DEFENSE_PROGRESS_RANGE = (0.45, 0.85)
MIDFIELD_PROGRESS_RANGE = (0.35, 0.75)
MIDFIELD_LONG_SHOT_PROBABILITY = 0.04
ATTACK_SHOT_RANGE = (0.30, 0.70)


FOUL_SHARE_OF_REMAINDER = {Zone.DEFENSE: 0.15, Zone.MIDFIELD: 0.25, Zone.ATTACK: 0.20}
CORNER_SHARE_OF_REMAINDER = 0.20


def _event_probabilities(state: MatchState) -> dict[EventType, float]:
    poss, other = state.possession_ratings, state.other_ratings

    if state.zone == Zone.DEFENSE:


        p_advance = _scaled_sigmoid(poss.possession - other.attack, *DEFENSE_PROGRESS_RANGE)
        remainder = 1.0 - p_advance
        p_foul = remainder * FOUL_SHARE_OF_REMAINDER[Zone.DEFENSE]
        p_change = remainder - p_foul
        return {EventType.ADVANCE: p_advance, EventType.FOUL: p_foul, EventType.POSSESSION_CHANGE: p_change}

    if state.zone == Zone.MIDFIELD:

        p_shot = MIDFIELD_LONG_SHOT_PROBABILITY
        p_advance = (1.0 - p_shot) * _scaled_sigmoid(poss.midfield - other.midfield, *MIDFIELD_PROGRESS_RANGE)
        remainder = 1.0 - p_shot - p_advance
        p_foul = remainder * FOUL_SHARE_OF_REMAINDER[Zone.MIDFIELD]
        p_change = remainder - p_foul
        return {
            EventType.SHOT: p_shot,
            EventType.ADVANCE: p_advance,
            EventType.FOUL: p_foul,
            EventType.POSSESSION_CHANGE: p_change,
        }


    p_shot = _scaled_sigmoid(poss.attack - other.defense, *ATTACK_SHOT_RANGE)
    remainder = 1.0 - p_shot
    p_foul = remainder * FOUL_SHARE_OF_REMAINDER[Zone.ATTACK]
    p_corner = remainder * CORNER_SHARE_OF_REMAINDER
    p_change = remainder - p_foul - p_corner
    return {
        EventType.SHOT: p_shot,
        EventType.FOUL: p_foul,
        EventType.CORNER: p_corner,
        EventType.POSSESSION_CHANGE: p_change,
    }


ON_TARGET_RANGE = (0.15, 0.55)
SAVE_RANGE = (0.35, 0.95)


def _goalkeeper(team: Team) -> Player:
    return next(p for p in team.players if p.position == Position.GK)


def _resolve_shot(state: MatchState, shooter: Player, rng: random.Random) -> ShotResult:
    defenders = [
        p for p in state.other_team.players
        if p.position in DEFENSE_POSITIONS and p.name not in state.other_removed
    ]
    defender = _select_weighted(defenders, "positioning", rng) if defenders else None
    defender_positioning = defender.attributes.positioning if defender else 10

    p_on_target = _scaled_sigmoid(shooter.attributes.finishing - defender_positioning, *ON_TARGET_RANGE)
    goalkeeper = _goalkeeper(state.other_team)

    if rng.random() >= p_on_target:
        return ShotResult(
            on_target=False, goal=False, shooter=shooter, goalkeeper=goalkeeper, defender=defender,
            on_target_probability=p_on_target, save_probability=None,
        )

    p_save = _scaled_sigmoid(goalkeeper.attributes.reflexes - shooter.attributes.finishing, *SAVE_RANGE)
    saved = rng.random() < p_save
    return ShotResult(
        on_target=True, goal=not saved, shooter=shooter, goalkeeper=goalkeeper, defender=defender,
        on_target_probability=p_on_target, save_probability=p_save,
    )


def _flip_zone(zone: Zone) -> Zone:
    return {Zone.ATTACK: Zone.DEFENSE, Zone.DEFENSE: Zone.ATTACK, Zone.MIDFIELD: Zone.MIDFIELD}[zone]


def _next_state(state: MatchState, event_type: EventType, shot: ShotResult | None) -> tuple[Zone, Team]:


    if event_type == EventType.ADVANCE:


        next_zone = Zone.MIDFIELD if state.zone == Zone.DEFENSE else Zone.ATTACK
        return next_zone, state.possession_team

    if event_type == EventType.FOUL:


        return state.zone, state.possession_team

    if event_type == EventType.CORNER:

        return Zone.ATTACK, state.possession_team

    if event_type == EventType.POSSESSION_CHANGE:
        return _flip_zone(state.zone), state.other_team

    if event_type == EventType.SHOT:
        assert shot is not None
        if shot.goal:

            return Zone.MIDFIELD, state.other_team


        return Zone.DEFENSE, state.other_team

    raise ValueError(f"Tip de eveniment necunoscut: {event_type}")


def decide_next_event(state: MatchState, rng: random.Random | None = None) -> EventOutcome:


    rng = rng or random.Random()
    probabilities = _event_probabilities(state)
    event_type = rng.choices(list(probabilities.keys()), weights=list(probabilities.values()), k=1)[0]

    player: Player | None = None
    shot: ShotResult | None = None
    acting_team = state.possession_team

    if event_type == EventType.SHOT:
        pool = _eligible_players(state.possession_team, SHOOTER_POOL_BY_ZONE[state.zone], state.possession_removed)
        shooter = _select_weighted(pool, "finishing", rng)
        shot = _resolve_shot(state, shooter, rng)
        player = shooter

    elif event_type in (EventType.FOUL, EventType.POSSESSION_CHANGE):
        pool = _eligible_players(state.other_team, DEFENDING_POOL_BY_ZONE[state.zone], state.other_removed)
        player = _select_weighted(pool, "tackling", rng)
        acting_team = state.other_team


    next_zone, next_possession_team = _next_state(state, event_type, shot)

    debug = EventDebugInfo(
        zone=state.zone,
        possession_team_name=state.possession_team.name,
        other_team_name=state.other_team.name,
        possession_ratings=state.possession_ratings,
        other_ratings=state.other_ratings,
        event_probabilities=probabilities,
        chosen_event_type=event_type,
        shooter_finishing=shot.shooter.attributes.finishing if shot else None,
        defender_positioning=(shot.defender.attributes.positioning if shot and shot.defender else None),
        goalkeeper_reflexes=shot.goalkeeper.attributes.reflexes if shot else None,
    )

    return EventOutcome(
        event_type=event_type,
        acting_team=acting_team,
        player=player,
        shot=shot,
        next_zone=next_zone,
        next_possession_team=next_possession_team,
        debug=debug,
    )
