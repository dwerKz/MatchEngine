

import dataclasses
import random
from dataclasses import dataclass

from football_sim.engine.probability_engine import (
    EventOutcome,
    EventType,
    MatchState,
    Zone,
    compute_effective_ratings,
    decide_next_event,
    generate_match_noise,
)
from football_sim.engine.team_ratings import TeamRatings, compute_team_ratings
from football_sim.models import Mentality, Pressing, TacticalInstructions, Team

REGULATION_HALF_MINUTES = 45.0


EVENT_DURATION_RANGES = {
    EventType.ADVANCE: (0.3, 1.2),
    EventType.POSSESSION_CHANGE: (0.2, 1.0),
    EventType.FOUL: (1.0, 2.5),
    EventType.CORNER: (0.5, 1.5),
    EventType.SHOT: (0.5, 1.5),
}
GOAL_CELEBRATION_RANGE = (1.0, 2.0)


STOPPAGE_BASE_MINUTES = 1.0
STOPPAGE_PER_FOUL = 0.15
STOPPAGE_PER_POSSESSION_CHANGE = 0.03
STOPPAGE_MAX_MINUTES = 8


YELLOW_CARD_BASE_PROBABILITY = 0.08
YELLOW_CARD_PRESSING_MODIFIER = {Pressing.LOW: -0.02, Pressing.MEDIUM: 0.0, Pressing.HIGH: 0.05}
YELLOW_CARD_MENTALITY_MODIFIER = {Mentality.DEFENSIVE: -0.01, Mentality.BALANCED: 0.0, Mentality.OFFENSIVE: 0.03}
RED_CARD_DIRECT_PROBABILITY = 0.015


INJURY_PROBABILITY_FOUL = 0.02
INJURY_PROBABILITY_TACKLE = 0.01


YELLOW_CARD_PROBABILITY = 0.10


def _yellow_card_probability(fouling_team: Team) -> float:

    p = (
        YELLOW_CARD_BASE_PROBABILITY
        + YELLOW_CARD_PRESSING_MODIFIER[fouling_team.tactics.pressing]
        + YELLOW_CARD_MENTALITY_MODIFIER[fouling_team.tactics.mentality]
    )
    return max(0.01, min(0.5, p))


def _resolve_card(outcome: EventOutcome, yellow_counts: dict, rng: random.Random) -> tuple[bool, bool, bool]:

    p_yellow = _yellow_card_probability(outcome.acting_team)
    roll = rng.random()

    if roll < RED_CARD_DIRECT_PROBABILITY:
        return False, True, False

    if roll < RED_CARD_DIRECT_PROBABILITY + p_yellow:
        already_carded = yellow_counts.get(outcome.player.name, 0) >= 1
        return True, already_carded, already_carded

    return False, False, False


def _resolve_injury(outcome: EventOutcome, rng: random.Random) -> bool:

    if outcome.event_type == EventType.FOUL:
        return rng.random() < INJURY_PROBABILITY_FOUL
    if outcome.event_type == EventType.POSSESSION_CHANGE:
        return rng.random() < INJURY_PROBABILITY_TACKLE
    return False


def _event_duration(outcome: EventOutcome, rng: random.Random) -> float:
    low, high = EVENT_DURATION_RANGES[outcome.event_type]
    duration = rng.uniform(low, high)
    if outcome.event_type == EventType.SHOT and outcome.shot is not None and outcome.shot.goal:
        duration += rng.uniform(*GOAL_CELEBRATION_RANGE)
    return duration


def _compute_stoppage_minutes(fouls: int, possession_changes: int) -> int:
    raw = STOPPAGE_BASE_MINUTES + fouls * STOPPAGE_PER_FOUL + possession_changes * STOPPAGE_PER_POSSESSION_CHANGE
    return max(1, min(STOPPAGE_MAX_MINUTES, round(raw)))


@dataclass(frozen=True)
class MatchEvent:


    half: int
    minute_in_half: float
    duration_minutes: float
    is_stoppage_time: bool
    possessing_team: Team

    outcome: EventOutcome
    yellow_card: bool
    home_score: int
    away_score: int

    red_card: bool = False
    second_yellow: bool = False
    injury: bool = False
    sent_off_player: str | None = None
    sent_off_team: Team | None = None

    @property
    def minute_label(self) -> str:

        base = 0 if self.half == 1 else 45
        whole_minute = int(self.minute_in_half) + 1
        if not self.is_stoppage_time:
            return f"{base + whole_minute}'"
        added = whole_minute - 45
        return f"{base + 45}+{added}'"


@dataclass(frozen=True)
class MatchResult:
    home_team: Team
    away_team: Team
    events: list[MatchEvent]
    home_score: int
    away_score: int
    first_half_stoppage: int
    second_half_stoppage: int
    seed: int | None
    home_players_sent_off: frozenset = frozenset()
    away_players_sent_off: frozenset = frozenset()


@dataclass(frozen=True)
class TacticChange:


    minute: float
    side: str
    tactics: TacticalInstructions

    def __post_init__(self) -> None:
        if self.side not in ("home", "away"):
            raise ValueError(f"side trebuie sa fie 'home' sau 'away', nu {self.side!r}")


def _active_tactics(
    base_tactics: TacticalInstructions, changes: list[TacticChange], total_elapsed: float
) -> TacticalInstructions:

    applicable = [c for c in changes if c.minute <= total_elapsed]
    if not applicable:
        return base_tactics
    return max(applicable, key=lambda c: c.minute).tactics


def _current_ratings(
    team: Team,
    changes: list[TacticChange],
    total_elapsed: float,
    is_home: bool,
    match_noise: float,
    removed: frozenset,
) -> TeamRatings:

    active_tactics = _active_tactics(team.tactics, changes, total_elapsed)
    active_team = team if active_tactics == team.tactics else dataclasses.replace(team, tactics=active_tactics)
    base_ratings = compute_team_ratings(active_team, fatigue_minutes=total_elapsed, excluded_player_names=removed)
    return compute_effective_ratings(base_ratings, is_home=is_home, match_noise=match_noise)


def _build_state(
    zone: Zone,
    possession_team: Team,
    home_team: Team,
    home_ratings: TeamRatings,
    away_team: Team,
    away_ratings: TeamRatings,
    home_removed: frozenset,
    away_removed: frozenset,
) -> MatchState:
    if possession_team is home_team:
        return MatchState(
            zone=zone, possession_team=home_team, possession_ratings=home_ratings,
            other_team=away_team, other_ratings=away_ratings,
            possession_removed=home_removed, other_removed=away_removed,
        )
    return MatchState(
        zone=zone, possession_team=away_team, possession_ratings=away_ratings,
        other_team=home_team, other_ratings=home_ratings,
        possession_removed=away_removed, other_removed=home_removed,
    )


def _simulate_half(
    half: int,
    kickoff_team: Team,
    home_team: Team,
    away_team: Team,
    home_noise: float,
    away_noise: float,
    home_tactic_changes: list[TacticChange],
    away_tactic_changes: list[TacticChange],
    elapsed_offset: float,
    home_score: int,
    away_score: int,
    home_removed: set,
    away_removed: set,
    home_yellow_counts: dict,
    away_yellow_counts: dict,
    rng: random.Random,
) -> tuple[list[MatchEvent], int, int, int]:

    events: list[MatchEvent] = []
    current_team = kickoff_team
    current_zone = Zone.MIDFIELD
    minute_in_half = 0.0
    fouls = 0
    possession_changes = 0
    stoppage_target: float | None = None
    stoppage_minutes = 0

    while True:
        is_stoppage_time = stoppage_target is not None
        total_elapsed = elapsed_offset + minute_in_half

        home_ratings_now = _current_ratings(
            home_team, home_tactic_changes, total_elapsed, True, home_noise, frozenset(home_removed)
        )
        away_ratings_now = _current_ratings(
            away_team, away_tactic_changes, total_elapsed, False, away_noise, frozenset(away_removed)
        )

        state = _build_state(
            current_zone, current_team, home_team, home_ratings_now, away_team, away_ratings_now,
            frozenset(home_removed), frozenset(away_removed),
        )
        outcome = decide_next_event(state, rng)
        duration = _event_duration(outcome, rng)

        acting_is_home = outcome.acting_team is home_team
        acting_removed_set = home_removed if acting_is_home else away_removed
        acting_yellow_counts = home_yellow_counts if acting_is_home else away_yellow_counts

        yellow_card = red_card = second_yellow = injury = False
        sent_off_player: str | None = None
        sent_off_team: Team | None = None

        if outcome.event_type == EventType.FOUL:
            fouls += 1
            yellow_card, red_card, second_yellow = _resolve_card(outcome, acting_yellow_counts, rng)
            if yellow_card and not red_card:
                acting_yellow_counts[outcome.player.name] = acting_yellow_counts.get(outcome.player.name, 0) + 1
            injury = _resolve_injury(outcome, rng)
        elif outcome.event_type == EventType.POSSESSION_CHANGE:
            possession_changes += 1
            injury = _resolve_injury(outcome, rng)

        if (red_card or injury) and outcome.player is not None:
            sent_off_player = outcome.player.name
            sent_off_team = outcome.acting_team
            acting_removed_set.add(outcome.player.name)

        if outcome.event_type == EventType.SHOT and outcome.shot is not None and outcome.shot.goal:
            if outcome.acting_team is home_team:
                home_score += 1
            else:
                away_score += 1

        events.append(
            MatchEvent(
                half=half,
                minute_in_half=minute_in_half,
                duration_minutes=duration,
                is_stoppage_time=is_stoppage_time,
                possessing_team=current_team,
                outcome=outcome,
                yellow_card=yellow_card,
                home_score=home_score,
                away_score=away_score,
                red_card=red_card,
                second_yellow=second_yellow,
                injury=injury,
                sent_off_player=sent_off_player,
                sent_off_team=sent_off_team,
            )
        )

        minute_in_half += duration
        current_zone = outcome.next_zone
        current_team = outcome.next_possession_team

        if stoppage_target is None and minute_in_half >= REGULATION_HALF_MINUTES:
            stoppage_minutes = _compute_stoppage_minutes(fouls, possession_changes)
            stoppage_target = REGULATION_HALF_MINUTES + stoppage_minutes

        if stoppage_target is not None and minute_in_half >= stoppage_target:
            break

    return events, home_score, away_score, stoppage_minutes


def simulate_match(
    home_team: Team,
    away_team: Team,
    seed: int | None = None,
    tactic_changes: list[TacticChange] | None = None,
) -> MatchResult:

    if home_team is away_team:


        raise ValueError(
            "home_team si away_team nu pot fi acelasi obiect Python (chiar daca "
            "reprezinta 'aceeasi echipa') - foloseste football_sim.fixtures.mirror_team() "
            "pentru a crea un al doilea obiect cu statistici identice."
        )

    tactic_changes = tactic_changes or []
    home_changes = [c for c in tactic_changes if c.side == "home"]
    away_changes = [c for c in tactic_changes if c.side == "away"]

    rng = random.Random(seed)
    home_noise = generate_match_noise(rng)
    away_noise = generate_match_noise(rng)


    home_removed: set = set()
    away_removed: set = set()
    home_yellow_counts: dict = {}
    away_yellow_counts: dict = {}


    first_half, home_score, away_score, first_stoppage = _simulate_half(
        half=1, kickoff_team=home_team,
        home_team=home_team, away_team=away_team,
        home_noise=home_noise, away_noise=away_noise,
        home_tactic_changes=home_changes, away_tactic_changes=away_changes,
        elapsed_offset=0.0,
        home_score=0, away_score=0,
        home_removed=home_removed, away_removed=away_removed,
        home_yellow_counts=home_yellow_counts, away_yellow_counts=away_yellow_counts,
        rng=rng,
    )
    second_half, home_score, away_score, second_stoppage = _simulate_half(
        half=2, kickoff_team=away_team,
        home_team=home_team, away_team=away_team,
        home_noise=home_noise, away_noise=away_noise,
        home_tactic_changes=home_changes, away_tactic_changes=away_changes,
        elapsed_offset=REGULATION_HALF_MINUTES + first_stoppage,
        home_score=home_score, away_score=away_score,
        home_removed=home_removed, away_removed=away_removed,
        home_yellow_counts=home_yellow_counts, away_yellow_counts=away_yellow_counts,
        rng=rng,
    )

    return MatchResult(
        home_team=home_team,
        away_team=away_team,
        events=first_half + second_half,
        home_score=home_score,
        away_score=away_score,
        first_half_stoppage=first_stoppage,
        second_half_stoppage=second_stoppage,
        seed=seed,
        home_players_sent_off=frozenset(home_removed),
        away_players_sent_off=frozenset(away_removed),
    )
