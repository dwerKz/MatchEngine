

import pytest

from football_sim.fixtures.league_teams import NEW_LEAGUE_TEAMS
from football_sim.fixtures.real_teams import REAL_FIXTURE_TEAMS
from football_sim.fixtures.sample_teams import ALL_FIXTURE_TEAMS
from football_sim.models import (
    FORMATION_SLOTS,
    FormationType,
    GoalkeeperAttributes,
    OutfieldAttributes,
    Player,
    Position,
    TacticalInstructions,
    Team,
)


def _make_gk(name="Portar Test"):
    return Player(
        name=name,
        position=Position.GK,
        attributes=GoalkeeperAttributes(
            speed=10, passing=10, reflexes=12, placement=12,
            positioning=10, stamina=10, strength=10, vision=10,
        ),
    )


def _make_outfield(name, position):
    return Player(
        name=name,
        position=position,
        attributes=OutfieldAttributes(
            speed=10, passing=10, finishing=10, tackling=10,
            positioning=10, stamina=10, strength=10, vision=10,
        ),
    )


@pytest.mark.parametrize("team", ALL_FIXTURE_TEAMS + REAL_FIXTURE_TEAMS + NEW_LEAGUE_TEAMS, ids=lambda t: t.name)
def test_fixture_teams_are_valid(team):
    assert len(team.players) == 11
    assert team.formation in FormationType


@pytest.mark.parametrize("formation", list(FormationType))
def test_every_formation_has_eleven_slots_with_exactly_one_gk(formation):
    slots = FORMATION_SLOTS[formation]
    assert len(slots) == 11
    assert slots.count(Position.GK) == 1


def test_valid_team_construction_succeeds():
    slots = FORMATION_SLOTS[FormationType.F_442][1:]
    players = [_make_gk()] + [
        _make_outfield(f"Jucator {i}", pos) for i, pos in enumerate(slots)
    ]
    team = Team(name="Echipa valida", players=players, formation=FormationType.F_442)
    assert team.name == "Echipa valida"
    assert isinstance(team.tactics, TacticalInstructions)


def test_team_requires_exactly_11_players():
    players = [_make_gk()] + [_make_outfield(f"J{i}", Position.CM) for i in range(9)]
    with pytest.raises(ValueError, match="11"):
        Team(name="Echipa incompleta", players=players, formation=FormationType.F_442)


def test_team_must_cover_formation_slots():
    players = [_make_gk()] + [_make_outfield(f"J{i}", Position.CM) for i in range(10)]
    with pytest.raises(ValueError, match="nu acopera sloturile"):
        Team(name="Echipa nepotrivita", players=players, formation=FormationType.F_442)


def test_duplicate_player_names_raise():
    slots = FORMATION_SLOTS[FormationType.F_442][1:]
    players = [_make_gk()] + [_make_outfield("Acelasi Nume", pos) for pos in slots]
    with pytest.raises(ValueError, match="duplicat"):
        Team(name="Echipa cu duplicate", players=players, formation=FormationType.F_442)


def test_attribute_above_max_raises():
    with pytest.raises(ValueError):
        OutfieldAttributes(
            speed=21, passing=10, finishing=10, tackling=10,
            positioning=10, stamina=10, strength=10, vision=10,
        )


def test_attribute_below_min_raises():
    with pytest.raises(ValueError):
        OutfieldAttributes(
            speed=10, passing=0, finishing=10, tackling=10,
            positioning=10, stamina=10, strength=10, vision=10,
        )


def test_goalkeeper_position_requires_goalkeeper_attributes():
    with pytest.raises(ValueError, match="portar"):
        Player(
            name="GK gresit",
            position=Position.GK,
            attributes=OutfieldAttributes(
                speed=10, passing=10, finishing=10, tackling=10,
                positioning=10, stamina=10, strength=10, vision=10,
            ),
        )


def test_outfield_position_rejects_goalkeeper_attributes():
    with pytest.raises(ValueError, match="jucator de camp"):
        Player(
            name="CM gresit",
            position=Position.CM,
            attributes=GoalkeeperAttributes(
                speed=10, passing=10, reflexes=10, placement=10,
                positioning=10, stamina=10, strength=10, vision=10,
            ),
        )
