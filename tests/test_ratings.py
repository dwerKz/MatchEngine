

import dataclasses

import pytest

from football_sim.engine.config import RATING_CEILING
from football_sim.engine import compute_team_ratings
from football_sim.teams import STRONG_TEAM, WEAK_TEAM, MEDIUM_TEAM
from football_sim.models import (
    FORMATION_SLOTS,
    FormationType,
    GoalkeeperAttributes,
    Mentality,
    OutfieldAttributes,
    Player,
    Position,
    Pressing,
    TacticalInstructions,
    Team,
)


def test_stronger_team_has_higher_attack_midfield_defense():
    strong = compute_team_ratings(STRONG_TEAM)
    weak = compute_team_ratings(WEAK_TEAM)

    assert strong.attack > weak.attack
    assert strong.midfield > weak.midfield
    assert strong.defense > weak.defense


def test_ratings_are_ordered_strong_medium_weak():
    strong = compute_team_ratings(STRONG_TEAM)
    medium = compute_team_ratings(MEDIUM_TEAM)
    weak = compute_team_ratings(WEAK_TEAM)

    for zone in ("attack", "midfield", "defense"):
        s, m, w = getattr(strong, zone), getattr(medium, zone), getattr(weak, zone)
        assert s > m > w, f"asteptam strong > medium > weak la {zone}, am avut {s} / {m} / {w}"


def test_offensive_mentality_raises_attack_and_lowers_defense():
    offensive = dataclasses.replace(
        MEDIUM_TEAM, tactics=dataclasses.replace(MEDIUM_TEAM.tactics, mentality=Mentality.OFFENSIVE)
    )
    defensive = dataclasses.replace(
        MEDIUM_TEAM, tactics=dataclasses.replace(MEDIUM_TEAM.tactics, mentality=Mentality.DEFENSIVE)
    )

    r_off = compute_team_ratings(offensive)
    r_def = compute_team_ratings(defensive)

    assert r_off.attack > r_def.attack
    assert r_off.defense < r_def.defense


def test_high_pressing_raises_possession_tendency():
    high_press = dataclasses.replace(
        MEDIUM_TEAM, tactics=dataclasses.replace(MEDIUM_TEAM.tactics, pressing=Pressing.HIGH)
    )
    low_press = dataclasses.replace(
        MEDIUM_TEAM, tactics=dataclasses.replace(MEDIUM_TEAM.tactics, pressing=Pressing.LOW)
    )

    assert compute_team_ratings(high_press).possession > compute_team_ratings(low_press).possession


def test_formation_modifiers_favor_midfield_for_433_over_442():
    from football_sim.engine.ratings import FORMATION_MODIFIERS

    assert FORMATION_MODIFIERS[FormationType.F_433]["midfield"] > FORMATION_MODIFIERS[FormationType.F_442]["midfield"]


def _uniform_team(value: int, formation: FormationType, tactics: TacticalInstructions) -> Team:
    players = []
    for i, pos in enumerate(FORMATION_SLOTS[formation]):
        if pos == Position.GK:
            attrs = GoalkeeperAttributes(
                speed=value, passing=value, reflexes=value, placement=value,
                positioning=value, stamina=value, strength=value, vision=value,
            )
        else:
            attrs = OutfieldAttributes(
                speed=value, passing=value, finishing=value, tackling=value,
                positioning=value, stamina=value, strength=value, vision=value,
            )
        players.append(Player(name=f"P{i}", position=pos, attributes=attrs))
    return Team(name="Uniform", players=players, formation=formation, tactics=tactics)


def test_ratings_stay_within_bounds_at_maximum_attributes():
    team = _uniform_team(
        20, FormationType.F_433,
        TacticalInstructions(mentality=Mentality.OFFENSIVE, pressing=Pressing.HIGH),
    )
    ratings = compute_team_ratings(team)
    for value in (ratings.attack, ratings.midfield, ratings.defense, ratings.possession):
        assert 0 <= value <= RATING_CEILING


def test_ratings_stay_within_bounds_at_minimum_attributes():
    team = _uniform_team(
        1, FormationType.F_352,
        TacticalInstructions(mentality=Mentality.DEFENSIVE, pressing=Pressing.LOW),
    )
    ratings = compute_team_ratings(team)
    for value in (ratings.attack, ratings.midfield, ratings.defense, ratings.possession):
        assert 0 <= value <= RATING_CEILING
