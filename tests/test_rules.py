import dataclasses

import pytest

from football_sim.engine import (
    EventType, Match, MatchState, TacticChange, Zone, compute_team_ratings, simulate_match,
)
from football_sim.engine.bench import generate_bench
from football_sim.engine.events import _event_probabilities
from football_sim.teams import FC_BARCELONA, LEAGUE_20, REAL_MADRID, STRONG_TEAM, WEAK_TEAM
from football_sim.models import Mentality, Position, TacticalInstructions, Width

ZONES = ("attack", "midfield", "defense", "possession")


def _total(ratings):
    return sum(getattr(ratings, z) for z in ZONES)


def _outfield(team):
    return [p for p in team.players if p.position != Position.GK]


@pytest.mark.parametrize("team", LEAGUE_20, ids=lambda t: t.name)
def test_losing_any_player_never_improves_a_rating(team):
    full = compute_team_ratings(team, fatigue_minutes=60)
    for player in _outfield(team):
        short = compute_team_ratings(team, fatigue_minutes=60, excluded_player_names=frozenset({player.name}))
        assert all(getattr(short, z) <= getattr(full, z) for z in ZONES), player.name
        assert _total(short) < _total(full), player.name


def test_a_player_who_just_came_on_is_not_tired():
    name = _outfield(STRONG_TEAM)[0].name
    tired = compute_team_ratings(STRONG_TEAM, fatigue_minutes=80)
    with_fresh = compute_team_ratings(STRONG_TEAM, fatigue_minutes=80, entered_at={name: 80})
    assert _total(with_fresh) > _total(tired)


def test_some_late_substitutions_help_and_some_do_not():
    better = total = 0
    for team in LEAGUE_20:
        base = _total(compute_team_ratings(team, fatigue_minutes=75))
        for incoming in generate_bench(team, seed=1):
            for i, out in enumerate(team.players):
                if out.position == Position.GK or incoming.position != out.position:
                    continue
                players = list(team.players)
                players[i] = incoming
                changed = dataclasses.replace(team, players=players)
                new = _total(compute_team_ratings(changed, fatigue_minutes=75, entered_at={incoming.name: 75}))
                better += new > base
                total += 1
    assert 0.1 < better / total < 0.9


def test_width_changes_midfield_attack_and_corners():
    def with_width(width):
        return dataclasses.replace(STRONG_TEAM, tactics=TacticalInstructions(width=width))

    narrow = compute_team_ratings(with_width(Width.NARROW))
    wide = compute_team_ratings(with_width(Width.WIDE))
    assert wide.attack > narrow.attack and wide.midfield < narrow.midfield

    def corner(width):
        r = compute_team_ratings(STRONG_TEAM)
        state = MatchState(Zone.ATTACK, STRONG_TEAM, r, WEAK_TEAM, r, possession_width=width)
        return _event_probabilities(state)[EventType.CORNER]

    assert corner(Width.WIDE) > corner(Width.NARROW)


def test_injured_player_can_be_replaced_but_sent_off_player_cannot():
    match = Match(FC_BARCELONA, REAL_MADRID, seed=1)
    hurt, banned = [p.name for p in _outfield(match.home.team)][:2]
    match.home.injured.add(hurt)
    match.home.sent_off.add(banned)
    with pytest.raises(ValueError):
        match.substitute("home", banned, 1)
    match.substitute("home", hurt, 1)
    assert match.result().home_players_on_pitch == 10


def test_only_five_substitutions_are_allowed():
    match = Match(FC_BARCELONA, REAL_MADRID, seed=1)
    for _ in range(5):
        match.substitute("home", _outfield(match.home.team)[0].name, 1)
    with pytest.raises(ValueError, match="5"):
        match.substitute("home", _outfield(match.home.team)[0].name, 1)


def test_simulated_matches_replace_injured_players():
    seen = 0
    for seed in range(200):
        result = simulate_match(FC_BARCELONA, REAL_MADRID, seed=seed)
        if result.home_players_injured and not result.home_players_sent_off:
            assert result.home_players_on_pitch == 11
            assert any(side == "home" for e in result.events for side, _, _ in e.substitutions)
            seen += 1
    assert seen


def test_tactic_change_follows_the_match_clock_not_elapsed_time():
    change = TacticChange(60, "home", TacticalInstructions(mentality=Mentality.DEFENSIVE))
    plain = simulate_match(FC_BARCELONA, REAL_MADRID, seed=5).events
    changed = simulate_match(FC_BARCELONA, REAL_MADRID, seed=5, tactic_changes=[change]).events
    first = next(a for a, b in zip(plain, changed) if a.outcome.debug != b.outcome.debug)
    assert first.half == 2
    assert 60 <= 45 + first.minute_in_half < 63
