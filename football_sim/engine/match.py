"""The one match loop, shared by the CLI, Monte Carlo and the web server."""

import dataclasses
import random
from dataclasses import dataclass, field

from football_sim.engine.config import (
    MAX_TACTICAL_SUBS,
    PENALTY_SHARE_OF_ATTACK_FOULS,
    TACTICAL_SUB_MIN_GAIN,
    TACTICAL_SUB_MINUTES,
    VICTIM_INJURY_SHARE_FOUL,
    VICTIM_INJURY_SHARE_TACKLE,
    MENTALITY_OPENNESS,
    EVENT_DURATION_RANGES,
    FATIGUE_REFRESH_MINUTES,
    GOAL_CELEBRATION_RANGE,
    MAX_SUBSTITUTIONS,
    REGULATION_HALF_MINUTES,
    STOPPAGE_BASE_MINUTES,
    STOPPAGE_MAX_MINUTES,
    STOPPAGE_PER_FOUL,
    STOPPAGE_PER_POSSESSION_CHANGE,
)
from football_sim.engine.discipline import resolve_card, resolve_injury
from football_sim.engine.events import (
    EventOutcome,
    EventType,
    MatchState,
    Zone,
    compute_effective_ratings,
    decide_next_event,
    generate_match_noise,
    penalty_outcome,
)
from football_sim.engine.ratings import TeamRatings, compute_team_ratings, overall_score
from football_sim.engine.bench import generate_bench, position_group
from football_sim.models import GoalkeeperAttributes, Player, Position, TacticalInstructions, Team


def _event_duration(outcome: EventOutcome, rng: random.Random) -> float:
    duration = rng.uniform(*EVENT_DURATION_RANGES[outcome.event_type])
    if outcome.shot is not None and outcome.shot.goal:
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
    injured_player: str | None = None
    injured_team: Team | None = None
    substitutions: tuple[tuple[str, str, str], ...] = ()  # (side, out, in), made automatically
    penalty_awarded: bool = False

    @property
    def minute_label(self) -> str:
        base = 0 if self.half == 1 else 45
        whole_minute = int(self.minute_in_half) + 1
        if not self.is_stoppage_time:
            return f"{base + whole_minute}'"
        return f"{base + 45}+{whole_minute - 45}'"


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
    home_players_injured: frozenset = frozenset()
    away_players_injured: frozenset = frozenset()
    home_players_on_pitch: int = 11
    away_players_on_pitch: int = 11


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


@dataclass
class Side:
    """Everything that changes for one team during a match."""

    team: Team
    bench: list[Player]
    noise: float
    is_home: bool
    changes: list[TacticChange]
    sent_off: set = field(default_factory=set)
    injured: set = field(default_factory=set)
    entered_at: dict = field(default_factory=dict)
    yellow_counts: dict = field(default_factory=dict)
    subs_used: int = 0
    tactical_subs: int = 0
    sub_windows: list = field(default_factory=lambda: list(TACTICAL_SUB_MINUTES))
    cache_key: tuple | None = None
    cached_ratings: TeamRatings | None = None

    @property
    def removed(self) -> frozenset:
        return frozenset(self.sent_off | self.injured)

    @property
    def players_on_pitch(self) -> int:
        return sum(p.name not in self.removed for p in self.team.players)


class Match:
    def __init__(
        self,
        home_team: Team,
        away_team: Team,
        seed: int | None = None,
        tactic_changes: list[TacticChange] | None = None,
        auto_subs: bool = False,
    ):
        if home_team is away_team:
            raise ValueError(
                "home_team si away_team nu pot fi acelasi obiect Python - "
                "foloseste mirror_team() pentru un al doilea obiect cu statistici identice."
            )
        changes = tactic_changes or []
        bench_seed = seed if seed is not None else random.randrange(2**31)
        self.seed = seed
        self.auto_subs = auto_subs
        self.rng = random.Random(seed)
        self.home, self.away = (
            Side(
                # Private copy: substitutions edit the player list in place.
                team=dataclasses.replace(team, players=list(team.players)),
                bench=generate_bench(team, seed=bench_seed * 2 + offset),
                noise=generate_match_noise(self.rng),
                is_home=name == "home",
                changes=[c for c in changes if c.side == name],
            )
            for name, team, offset in (("home", home_team, 1), ("away", away_team, 2))
        )
        self.events: list[MatchEvent] = []
        self.home_score = 0
        self.away_score = 0
        self.first_half_stoppage = 0
        self.second_half_stoppage = 0
        self.finished = False
        self._halftime_pending = False
        self.penalty_pending = False
        self._start_half(1, self.home)

    def _start_half(self, half: int, kickoff: Side) -> None:
        self.half = half
        self.minute_in_half = 0.0
        self.zone = Zone.MIDFIELD
        self.possession = kickoff
        self.from_corner = False
        self.stoppage_target: float | None = None
        self.stoppage_minutes = 0
        self.fouls_this_half = 0
        self.changes_this_half = 0

    def side(self, name: str) -> Side:
        if name not in ("home", "away"):
            raise ValueError("side trebuie sa fie 'home' sau 'away'")
        return self.home if name == "home" else self.away

    @property
    def elapsed(self) -> float:
        offset = 0.0 if self.half == 1 else REGULATION_HALF_MINUTES + self.first_half_stoppage
        return offset + self.minute_in_half

    @property
    def clock(self) -> float:
        """Match minute as shown on screen; first-half stoppage time stays at 45."""
        if self.half == 1:
            return min(self.minute_in_half, REGULATION_HALF_MINUTES)
        return REGULATION_HALF_MINUTES + self.minute_in_half

    def _current_team(self, side: Side) -> Team:
        tactics = _active_tactics(side.team.tactics, side.changes, self.clock)
        return side.team if tactics == side.team.tactics else dataclasses.replace(side.team, tactics=tactics)

    def _ratings(self, side: Side) -> TeamRatings:
        # Fatigue moves slowly, so ratings are refreshed every few minutes or when the lineup changes.
        minutes = self.elapsed // FATIGUE_REFRESH_MINUTES * FATIGUE_REFRESH_MINUTES
        team, removed = self._current_team(side), side.removed
        key = (minutes, removed, side.subs_used, team.tactics)
        if key != side.cache_key:
            base = compute_team_ratings(
                team, fatigue_minutes=minutes, excluded_player_names=removed, entered_at=side.entered_at
            )
            side.cache_key = key
            side.cached_ratings = compute_effective_ratings(base, is_home=side.is_home, match_noise=side.noise)
        return side.cached_ratings

    def substitute(self, side_name: str, out_name: str, bench_index: int) -> dict:
        side = self.side(side_name)
        if self.finished:
            raise ValueError("meciul s-a terminat")
        if side.subs_used >= MAX_SUBSTITUTIONS:
            raise ValueError(f"maximum {MAX_SUBSTITUTIONS} schimbari pe echipa")
        if out_name in side.sent_off:
            raise ValueError(f"'{out_name}' a fost eliminat si nu poate fi inlocuit")
        if bench_index < 0 or bench_index >= len(side.bench):
            raise ValueError("index de banca invalid")
        idx = next((i for i, p in enumerate(side.team.players) if p.name == out_name), None)
        if idx is None:
            raise ValueError(f"jucatorul '{out_name}' nu e in teren")

        out_player = side.team.players[idx]
        bench_player = side.bench[bench_index]
        if (out_player.position == Position.GK) != isinstance(bench_player.attributes, GoalkeeperAttributes):
            raise ValueError(
                "un portar poate fi inlocuit doar cu alt portar, si un jucator de camp "
                "doar cu alt jucator de camp"
            )
        incoming = dataclasses.replace(bench_player, position=out_player.position)
        side.team.players[idx] = incoming
        side.bench.pop(bench_index)
        side.subs_used += 1
        side.entered_at[incoming.name] = self.elapsed
        return {"out": out_player.name, "in": incoming.name, "position": out_player.position.value}

    def _replace_injured(self, side_name: str, out_name: str) -> tuple[str, str] | None:
        side = self.side(side_name)
        position = next(p.position for p in side.team.players if p.name == out_name)
        candidates = [
            (player.position != position, player.position not in position_group(position), index)
            for index, player in enumerate(side.bench)
            if (player.position == Position.GK) == (position == Position.GK)
        ]
        if not candidates or side.subs_used >= MAX_SUBSTITUTIONS:
            return None
        made = self.substitute(side_name, out_name, min(candidates)[2])
        return made["out"], made["in"]

    def _replace_tired(self, side_name: str) -> list[tuple[str, str]]:
        side = self.side(side_name)
        made = []
        while side.sub_windows and self.clock >= side.sub_windows[0]:
            side.sub_windows.pop(0)
            if side.subs_used >= MAX_SUBSTITUTIONS or side.tactical_subs >= MAX_TACTICAL_SUBS:
                break
            options = []
            for player in side.team.players:
                if player.position == Position.GK or player.name in side.removed:
                    continue
                minutes = self.elapsed - side.entered_at.get(player.name, 0.0)
                tired = overall_score(player.attributes, minutes, side.team.tactics.pressing)
                for index, reserve in enumerate(side.bench):
                    if reserve.position in position_group(player.position):
                        gain = overall_score(reserve.attributes) - tired
                        options.append((gain, player.name, index))
            if not options:
                break
            gain, out_name, index = max(options)
            if gain >= TACTICAL_SUB_MIN_GAIN:
                change = self.substitute(side_name, out_name, index)
                side.tactical_subs += 1
                made.append((change["out"], change["in"]))
        return made

    def step(self) -> MatchEvent | None:
        """Play the next event. Returns None once the match is over."""
        if self.finished:
            return None
        if self._halftime_pending:
            self._halftime_pending = False
            self._start_half(2, self.away)

        attacking = self.possession
        defending = self.away if attacking is self.home else self.home
        state = MatchState(
            zone=self.zone,
            possession_team=attacking.team,
            possession_ratings=self._ratings(attacking),
            other_team=defending.team,
            other_ratings=self._ratings(defending),
            possession_removed=attacking.removed,
            other_removed=defending.removed,
            possession_width=self._current_team(attacking).tactics.width,
            openness=(
                MENTALITY_OPENNESS[self._current_team(attacking).tactics.mentality]
                * MENTALITY_OPENNESS[self._current_team(defending).tactics.mentality]
            ),
            from_corner=self.from_corner,
            possession_missing=len(attacking.team.players) - attacking.players_on_pitch,
            other_missing=len(defending.team.players) - defending.players_on_pitch,
        )
        if self.penalty_pending:
            self.penalty_pending = False
            outcome = penalty_outcome(state, self.rng)
        else:
            outcome = decide_next_event(state, self.rng)
        duration = _event_duration(outcome, self.rng)
        acting = attacking if outcome.acting_team is attacking.team else defending

        yellow_card = red_card = second_yellow = injury = penalty_awarded = False
        sent_off_player = sent_off_team = injured_player = injured_team = None
        if outcome.event_type == EventType.FOUL:
            self.fouls_this_half += 1
            yellow_card, red_card, second_yellow = resolve_card(
                outcome, acting.yellow_counts, self.rng, self._current_team(acting)
            )
            if yellow_card and not red_card:
                name = outcome.player.name
                acting.yellow_counts[name] = acting.yellow_counts.get(name, 0) + 1
            if red_card:
                sent_off_player, sent_off_team = outcome.player.name, acting.team
                acting.sent_off.add(sent_off_player)
            if state.zone == Zone.ATTACK:
                penalty_awarded = self.rng.random() < PENALTY_SHARE_OF_ATTACK_FOULS
                self.penalty_pending = penalty_awarded
        elif outcome.event_type == EventType.POSSESSION_CHANGE:
            self.changes_this_half += 1

        if resolve_injury(outcome, self.rng):
            # The player on the receiving end is hurt more often than the one tackling.
            victim_share = (
                VICTIM_INJURY_SHARE_FOUL if outcome.event_type == EventType.FOUL else VICTIM_INJURY_SHARE_TACKLE
            )
            hurt_side, hurt = acting, outcome.player
            if self.rng.random() < victim_share:
                hurt_side = attacking
                hurt = self.rng.choice([
                    p for p in attacking.team.players
                    if p.position != Position.GK and p.name not in attacking.removed
                ])
            if hurt.name not in hurt_side.sent_off:
                injury = True
                injured_player, injured_team = hurt.name, hurt_side.team
                hurt_side.injured.add(injured_player)

        if outcome.shot is not None and outcome.shot.goal:
            if acting is self.home:
                self.home_score += 1
            else:
                self.away_score += 1

        substitutions = []
        if self.auto_subs:
            if injury:
                side_name = "home" if injured_team is self.home.team else "away"
                if made := self._replace_injured(side_name, injured_player):
                    substitutions.append((side_name, *made))
            for side_name in ("home", "away"):
                substitutions.extend((side_name, *made) for made in self._replace_tired(side_name))

        event = MatchEvent(
            half=self.half,
            minute_in_half=self.minute_in_half,
            duration_minutes=duration,
            is_stoppage_time=self.stoppage_target is not None,
            possessing_team=attacking.team,
            outcome=outcome,
            yellow_card=yellow_card,
            home_score=self.home_score,
            away_score=self.away_score,
            red_card=red_card,
            second_yellow=second_yellow,
            injury=injury,
            sent_off_player=sent_off_player,
            sent_off_team=sent_off_team,
            injured_player=injured_player,
            injured_team=injured_team,
            substitutions=tuple(substitutions),
            penalty_awarded=penalty_awarded,
        )
        self.events.append(event)

        self.minute_in_half += duration
        self.zone = outcome.next_zone
        # A corner stays "live" through a foul, until something else happens.
        if outcome.event_type != EventType.FOUL:
            self.from_corner = outcome.event_type == EventType.CORNER
        self.possession = self.home if outcome.next_possession_team is self.home.team else self.away
        self._check_end_of_half()
        return event

    def _check_end_of_half(self) -> None:
        if self.penalty_pending:
            return  # a penalty is taken even if time is up
        if self.stoppage_target is None and self.minute_in_half >= REGULATION_HALF_MINUTES:
            self.stoppage_minutes = _compute_stoppage_minutes(self.fouls_this_half, self.changes_this_half)
            self.stoppage_target = REGULATION_HALF_MINUTES + self.stoppage_minutes
        if self.stoppage_target is None or self.minute_in_half < self.stoppage_target:
            return
        if self.half == 1:
            self.first_half_stoppage = self.stoppage_minutes
            self._halftime_pending = True
        else:
            self.second_half_stoppage = self.stoppage_minutes
            self.finished = True

    def result(self) -> MatchResult:
        """The match so far (complete once `finished` is True)."""
        return MatchResult(
            home_team=self.home.team,
            away_team=self.away.team,
            events=list(self.events),
            home_score=self.home_score,
            away_score=self.away_score,
            first_half_stoppage=self.first_half_stoppage,
            second_half_stoppage=self.second_half_stoppage,
            seed=self.seed,
            home_players_sent_off=frozenset(self.home.sent_off),
            away_players_sent_off=frozenset(self.away.sent_off),
            home_players_injured=frozenset(self.home.injured),
            away_players_injured=frozenset(self.away.injured),
            home_players_on_pitch=self.home.players_on_pitch,
            away_players_on_pitch=self.away.players_on_pitch,
        )


def simulate_match(
    home_team: Team,
    away_team: Team,
    seed: int | None = None,
    tactic_changes: list[TacticChange] | None = None,
) -> MatchResult:
    match = Match(home_team, away_team, seed=seed, tactic_changes=tactic_changes, auto_subs=True)
    while match.step() is not None:
        pass
    return match.result()
