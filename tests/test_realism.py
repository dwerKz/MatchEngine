"""Behaviour the numbers have to show over many matches, not just in one rating."""

import dataclasses
import random
from collections import Counter

from football_sim.engine import (
    EventType,
    Match,
    compute_effective_ratings,
    compute_team_ratings,
    run_monte_carlo,
    simulate_match,
)
from football_sim.engine.config import HOME_ADVANTAGE_BONUS, RATING_CEILING
from football_sim.engine.ratings import DEFENSE_POSITIONS, MIDFIELD_POSITIONS
from football_sim.models import Mentality, Pressing, TacticalInstructions
from football_sim.teams import LEAGUE_20, TEAMS

ZONES = ("attack", "midfield", "defense", "possession")


def test_home_advantage_is_not_swallowed_by_the_rating_ceiling():
    for team in LEAGUE_20:
        base = compute_team_ratings(team)
        home = compute_effective_ratings(base, is_home=True, match_noise=0.0)
        for zone in ZONES:
            assert getattr(home, zone) - getattr(base, zone) == HOME_ADVANTAGE_BONUS, (team.name, zone)
            assert getattr(home, zone) < RATING_CEILING


def _line(position):
    if position in DEFENSE_POSITIONS:
        return "defence"
    return "midfield" if position in MIDFIELD_POSITIONS else "attack"


def test_goals_are_shared_between_the_lines():
    goals = Counter()
    for seed in range(600):
        home, away = random.Random(seed).sample(LEAGUE_20, 2)
        for event in simulate_match(home, away, seed=seed).events:
            shot = event.outcome.shot
            if shot and shot.goal and event.outcome.event_type == EventType.SHOT:
                goals[_line(shot.shooter.position)] += 1
    share = {line: count / sum(goals.values()) for line, count in goals.items()}
    assert 0.50 <= share["attack"] <= 0.70
    assert 0.20 <= share["midfield"] <= 0.36
    assert 0.08 <= share["defence"] <= 0.18


def _goals_with_ten_men(sent_off_position, matches=250):
    """Goals for and against the home side, relative to the same matches at full strength."""
    for_full = against_full = for_short = against_short = 0
    for key in ("barcelona", "napoli", "chelsea", "benfica"):
        team = TEAMS[key]
        clone = dataclasses.replace(team, name="clone")
        out = next((p.name for p in team.players if p.position.value == sent_off_position), None)
        for seed in range(matches):
            full = simulate_match(team, clone, seed=seed)
            short = Match(team, clone, seed=seed, auto_subs=True)
            short.home.sent_off.add(out)
            while short.step():
                pass
            for_full += full.home_score
            against_full += full.away_score
            for_short += short.home_score
            against_short += short.away_score
    return for_short / for_full, against_short / against_full


def test_ten_men_score_about_a_third_less_and_concede_about_a_quarter_more():
    # Vecer, Kopriva and Ichiba (2009): scoring intensity about 2/3 for ten men, 5/4 for their opponent.
    defender, striker = _goals_with_ten_men("CB"), _goals_with_ten_men("ST")
    scored, conceded = (defender[0] + striker[0]) / 2, (defender[1] + striker[1]) / 2
    assert 0.57 <= scored <= 0.77
    assert 1.15 <= conceded <= 1.40


def _points(home, away, mentality, matches):
    home = dataclasses.replace(home, tactics=TacticalInstructions(mentality=mentality))
    result = run_monte_carlo(home, away, n=matches, seed=11)
    return 3 * result.home_win_pct + result.draw_pct, result.average_home_goals + result.average_away_goals


def test_mentality_is_a_trade_off_that_depends_on_the_opponent():
    underdog, favourite = TEAMS["benfica"], TEAMS["city"]
    open_points, open_goals = _points(underdog, favourite, Mentality.OFFENSIVE, 2000)
    tight_points, tight_goals = _points(underdog, favourite, Mentality.DEFENSIVE, 2000)
    assert open_goals > tight_goals * 1.15
    assert tight_points > open_points

    weak = TEAMS["fulger"]
    assert _points(favourite, weak, Mentality.OFFENSIVE, 2000)[0] > _points(favourite, weak, Mentality.DEFENSIVE, 2000)[0]


def test_high_pressing_tires_a_team_faster():
    def fade(pressing):
        team = dataclasses.replace(TEAMS["napoli"], tactics=TacticalInstructions(pressing=pressing))
        return compute_team_ratings(team).midfield - compute_team_ratings(team, fatigue_minutes=85).midfield

    assert fade(Pressing.HIGH) > fade(Pressing.MEDIUM) > fade(Pressing.LOW)


def _many_matches(count):
    for seed in range(count):
        home, away = random.Random(seed).sample(LEAGUE_20, 2)
        yield simulate_match(home, away, seed=seed)


def test_penalties_are_about_as_common_and_as_deadly_as_in_real_football():
    taken = scored = 0
    matches = 1200
    for result in _many_matches(matches):
        previous = None
        for event in result.events:
            if event.outcome.event_type == EventType.PENALTY:
                assert previous.outcome.event_type == EventType.FOUL and previous.penalty_awarded
                assert event.possessing_team is previous.possessing_team
                taken += 1
                scored += event.outcome.shot.goal
            previous = event
    assert 0.18 <= taken / matches <= 0.38
    assert 0.68 <= scored / taken <= 0.85


def test_injuries_hit_both_the_tackler_and_the_player_tackled():
    tackler = victim = 0
    for result in _many_matches(800):
        for event in result.events:
            if event.injury:
                if event.injured_team is event.outcome.acting_team:
                    tackler += 1
                else:
                    victim += 1
    assert tackler and victim > tackler


def test_simulated_teams_replace_tired_players_but_keep_changes_for_injuries():
    tired_changes = matches_with_changes = 0
    for result in _many_matches(100):
        made = [s for e in result.events for s in e.substitutions]
        for side in ("home", "away"):
            assert sum(s[0] == side for s in made) <= 5
        matches_with_changes += bool(made)
        tired_changes += sum(
            1 for e in result.events for s in e.substitutions if e.half == 2 and e.minute_in_half >= 15
        )
    assert matches_with_changes >= 80
    assert tired_changes >= 150
