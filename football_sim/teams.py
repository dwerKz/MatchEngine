"""Team registry, loaded from data/teams.json."""

import dataclasses
import json
from pathlib import Path

from football_sim.models import (
    DefensiveLine,
    FormationType,
    GoalkeeperAttributes,
    Mentality,
    OutfieldAttributes,
    Player,
    Position,
    Pressing,
    TacticalInstructions,
    Team,
    Tempo,
    Width,
)

DATA_FILE = Path(__file__).parent / "data" / "teams.json"


def _player(data: dict) -> Player:
    fields = dict(data)
    name, position = fields.pop("name"), Position(fields.pop("position"))
    attributes = GoalkeeperAttributes if position == Position.GK else OutfieldAttributes
    return Player(name, position, attributes(**fields))


def _team(data: dict) -> Team:
    t = data["tactics"]
    return Team(
        name=data["name"],
        formation=FormationType(data["formation"]),
        tactics=TacticalInstructions(
            Mentality(t["mentality"]),
            Pressing(t["pressing"]),
            Tempo(t["tempo"]),
            Width(t["width"]),
            DefensiveLine(t["defensive_line"]),
        ),
        players=[_player(p) for p in data["players"]],
    )


_DATA = json.loads(DATA_FILE.read_text(encoding="utf-8"))

TEAMS: dict[str, Team] = {d["key"]: _team(d) for d in _DATA}
COLORS: dict[str, tuple[str, str]] = {d["name"]: tuple(d["colors"]) for d in _DATA}

LEAGUE_20 = [TEAMS[d["key"]] for d in _DATA if d["group"] == "club"]
ALL_FIXTURE_TEAMS = [TEAMS[d["key"]] for d in _DATA if d["group"] == "demo"]
REAL_FIXTURE_TEAMS = LEAGUE_20[:3]
NEW_LEAGUE_TEAMS = LEAGUE_20[3:]

STRONG_TEAM, MEDIUM_TEAM, WEAK_TEAM = ALL_FIXTURE_TEAMS
(
    FC_BARCELONA, REAL_MADRID, MANCHESTER_CITY, LIVERPOOL, ARSENAL, MANCHESTER_UNITED,
    CHELSEA, BAYERN_MUNICH, BORUSSIA_DORTMUND, PSG, INTER_MILAN, AC_MILAN, JUVENTUS,
    NAPOLI, ATLETICO_MADRID, TOTTENHAM, BAYER_LEVERKUSEN, NEWCASTLE_UNITED, RB_LEIPZIG,
    BENFICA,
) = LEAGUE_20


def mirror_team(team: Team, name_suffix: str = " (oaspete)") -> Team:
    return dataclasses.replace(team, name=team.name + name_suffix)


def weaken_team(team: Team, delta: int = 4, name_suffix: str = " B") -> Team:
    def shift(attrs):
        shifted = {k: max(1, min(20, v - delta)) for k, v in dataclasses.asdict(attrs).items()}
        return type(attrs)(**shifted)

    players = [dataclasses.replace(p, attributes=shift(p.attributes)) for p in team.players]
    return dataclasses.replace(team, name=team.name + name_suffix, players=players)
