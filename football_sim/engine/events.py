

import math
import random
from dataclasses import dataclass
from enum import Enum

from football_sim.engine.config import (
    PENALTY_CONVERSION_RANGE,
    PENALTY_MISS_ON_TARGET,
    MAN_DOWN_FACTOR,
    MAN_UP_FACTOR,
    CORNER_SHOOTER_WEIGHTS,
    HEADER_SKILL_OFFSET,
    LONG_SHOT_SHOOTER_WEIGHTS,
    OPEN_PLAY_SHOOTER_WEIGHTS,
    RATING_CEILING,
    ATTACK_SHOT_RANGE,
    CORNER_SHARE_OF_REMAINDER,
    DEFENSE_PROGRESS_RANGE,
    FOUL_SHARE_OF_REMAINDER,
    HOME_ADVANTAGE_BONUS,
    MATCH_NOISE_STD_DEV,
    MIDFIELD_LONG_SHOT_PROBABILITY,
    MIDFIELD_PROGRESS_RANGE,
    ON_TARGET_RANGE,
    SAVE_RANGE,
    SIGMOID_STEEPNESS,
    WIDTH_CORNER_FACTOR,
)
from football_sim.models.pitch import EventType, Zone
from football_sim.engine.ratings import (
    ATTACK_POSITIONS,
    DEFENSE_POSITIONS,
    MIDFIELD_POSITIONS,
    TeamRatings,
)
from football_sim.models import Player, Position, Team, Width


def _clamp(value: float) -> float:
    return max(0.0, min(RATING_CEILING, value))


def sigmoid(diff: float, steepness: float = SIGMOID_STEEPNESS) -> float:
    return 1.0 / (1.0 + math.exp(-steepness * diff))


def _scaled_sigmoid(diff: float, low: float, high: float, steepness: float = SIGMOID_STEEPNESS) -> float:

    return low + (high - low) * sigmoid(diff, steepness)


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


@dataclass(frozen=True)
class MatchState:
    zone: Zone
    possession_team: Team
    possession_ratings: TeamRatings
    other_team: Team
    other_ratings: TeamRatings


    possession_removed: frozenset = frozenset()
    other_removed: frozenset = frozenset()
    possession_width: Width = Width.NORMAL
    from_corner: bool = False
    possession_missing: int = 0
    other_missing: int = 0
    openness: float = 1.0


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


def _line(position: Position) -> str:
    if position in DEFENSE_POSITIONS:
        return "defence"
    return "midfield" if position in MIDFIELD_POSITIONS else "attack"


def _header_skill(player: Player) -> float:
    return (player.attributes.strength + player.attributes.positioning) / 2 - HEADER_SKILL_OFFSET


def _select_shooter(state: "MatchState", rng: random.Random) -> tuple[Player, float]:
    """Pick who shoots and the skill that shot is taken with."""
    pool = [
        p for p in state.possession_team.players
        if p.position != Position.GK and p.name not in state.possession_removed
    ]
    if state.from_corner:
        line_weights, skill = CORNER_SHOOTER_WEIGHTS, _header_skill
    else:
        line_weights = OPEN_PLAY_SHOOTER_WEIGHTS if state.zone == Zone.ATTACK else LONG_SHOT_SHOOTER_WEIGHTS
        skill = lambda p: p.attributes.finishing
    weights = [line_weights[_line(p.position)] * max(1.0, skill(p)) for p in pool]
    shooter = rng.choices(pool, weights=weights, k=1)[0]
    return shooter, max(1.0, skill(shooter))


DEFENDING_POOL_BY_ZONE = {
    Zone.DEFENSE: MIDFIELD_POSITIONS | ATTACK_POSITIONS,
    Zone.MIDFIELD: MIDFIELD_POSITIONS,
    Zone.ATTACK: DEFENSE_POSITIONS | MIDFIELD_POSITIONS,
}


def _event_probabilities(state: MatchState) -> dict[EventType, float]:
    poss, other = state.possession_ratings, state.other_ratings
    # Applies to every step towards goal: fewer for the short side, more for its opponent.
    numbers = MAN_DOWN_FACTOR ** state.possession_missing * MAN_UP_FACTOR ** state.other_missing

    if state.zone == Zone.DEFENSE:


        p_advance = min(0.95, numbers * _scaled_sigmoid(poss.possession - other.attack, *DEFENSE_PROGRESS_RANGE))
        remainder = 1.0 - p_advance
        p_foul = remainder * FOUL_SHARE_OF_REMAINDER[Zone.DEFENSE]
        p_change = remainder - p_foul
        return {EventType.ADVANCE: p_advance, EventType.FOUL: p_foul, EventType.POSSESSION_CHANGE: p_change}

    if state.zone == Zone.MIDFIELD:

        p_shot = MIDFIELD_LONG_SHOT_PROBABILITY * numbers * state.openness
        p_advance = (1.0 - p_shot) * min(
            0.95, numbers * _scaled_sigmoid(poss.midfield - other.midfield, *MIDFIELD_PROGRESS_RANGE)
        )
        remainder = 1.0 - p_shot - p_advance
        p_foul = remainder * FOUL_SHARE_OF_REMAINDER[Zone.MIDFIELD]
        p_change = remainder - p_foul
        return {
            EventType.SHOT: p_shot,
            EventType.ADVANCE: p_advance,
            EventType.FOUL: p_foul,
            EventType.POSSESSION_CHANGE: p_change,
        }


    p_shot = min(0.9, numbers * state.openness * _scaled_sigmoid(poss.attack - other.defense, *ATTACK_SHOT_RANGE))
    remainder = 1.0 - p_shot
    p_foul = remainder * FOUL_SHARE_OF_REMAINDER[Zone.ATTACK]
    p_corner = remainder * CORNER_SHARE_OF_REMAINDER * WIDTH_CORNER_FACTOR[state.possession_width]
    p_change = remainder - p_foul - p_corner
    return {
        EventType.SHOT: p_shot,
        EventType.FOUL: p_foul,
        EventType.CORNER: p_corner,
        EventType.POSSESSION_CHANGE: p_change,
    }


def _goalkeeper(team: Team) -> Player:
    return next(p for p in team.players if p.position == Position.GK)


def _resolve_shot(
    state: MatchState, shooter: Player, rng: random.Random, skill: float | None = None
) -> ShotResult:
    skill = shooter.attributes.finishing if skill is None else skill
    defenders = [
        p for p in state.other_team.players
        if p.position in DEFENSE_POSITIONS and p.name not in state.other_removed
    ]
    defender = _select_weighted(defenders, "positioning", rng) if defenders else None
    defender_positioning = defender.attributes.positioning if defender else 10

    p_on_target = _scaled_sigmoid(skill - defender_positioning, *ON_TARGET_RANGE)
    goalkeeper = _goalkeeper(state.other_team)

    if rng.random() >= p_on_target:
        return ShotResult(
            on_target=False, goal=False, shooter=shooter, goalkeeper=goalkeeper, defender=defender,
            on_target_probability=p_on_target, save_probability=None,
        )

    p_save = _scaled_sigmoid(goalkeeper.attributes.reflexes - skill, *SAVE_RANGE)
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

    if event_type in (EventType.SHOT, EventType.PENALTY):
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
        shooter, skill = _select_shooter(state, rng)
        shot = _resolve_shot(state, shooter, rng, skill)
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


def penalty_outcome(state: MatchState, rng: random.Random) -> EventOutcome:
    """The best finisher on the pitch against the keeper."""
    takers = [
        p for p in state.possession_team.players
        if p.position != Position.GK and p.name not in state.possession_removed
    ]
    taker = max(takers, key=lambda p: p.attributes.finishing)
    goalkeeper = _goalkeeper(state.other_team)
    p_goal = _scaled_sigmoid(
        taker.attributes.finishing - goalkeeper.attributes.reflexes, *PENALTY_CONVERSION_RANGE
    )
    goal = rng.random() < p_goal
    shot = ShotResult(
        on_target=goal or rng.random() < PENALTY_MISS_ON_TARGET,
        goal=goal, shooter=taker, goalkeeper=goalkeeper, defender=None,
        on_target_probability=1.0, save_probability=1.0 - p_goal,
    )
    next_zone, next_possession_team = _next_state(state, EventType.PENALTY, shot)
    debug = EventDebugInfo(
        zone=state.zone,
        possession_team_name=state.possession_team.name,
        other_team_name=state.other_team.name,
        possession_ratings=state.possession_ratings,
        other_ratings=state.other_ratings,
        event_probabilities={EventType.PENALTY: 1.0},
        chosen_event_type=EventType.PENALTY,
        shooter_finishing=taker.attributes.finishing,
        goalkeeper_reflexes=goalkeeper.attributes.reflexes,
    )
    return EventOutcome(
        event_type=EventType.PENALTY, acting_team=state.possession_team, player=taker, shot=shot,
        next_zone=next_zone, next_possession_team=next_possession_team, debug=debug,
    )
