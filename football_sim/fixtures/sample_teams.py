

from football_sim.models import (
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


def _gk(name, *, speed, passing, reflexes, placement, positioning, stamina, strength, vision):
    return Player(
        name=name,
        position=Position.GK,
        attributes=GoalkeeperAttributes(
            speed=speed, passing=passing, reflexes=reflexes, placement=placement,
            positioning=positioning, stamina=stamina, strength=strength, vision=vision,
        ),
    )


def _outfield(name, position, *, speed, passing, finishing, tackling, positioning, stamina, strength, vision):
    return Player(
        name=name,
        position=position,
        attributes=OutfieldAttributes(
            speed=speed, passing=passing, finishing=finishing, tackling=tackling,
            positioning=positioning, stamina=stamina, strength=strength, vision=vision,
        ),
    )


STRONG_TEAM = Team(
    name="FC Atlas",
    formation=FormationType.F_433,
    tactics=TacticalInstructions(mentality=Mentality.OFFENSIVE, pressing=Pressing.HIGH),
    players=[
        _gk("I. Barbu", speed=12, passing=14, reflexes=18, placement=18,
            positioning=17, stamina=15, strength=15, vision=13),
        _outfield("A. Sandu", Position.LB, speed=17, passing=15, finishing=9, tackling=16,
                  positioning=16, stamina=17, strength=14, vision=14),
        _outfield("M. Dinu", Position.CB, speed=14, passing=15, finishing=6, tackling=18,
                  positioning=18, stamina=16, strength=17, vision=13),
        _outfield("R. Toma", Position.CB, speed=13, passing=14, finishing=6, tackling=17,
                  positioning=17, stamina=15, strength=18, vision=12),
        _outfield("C. Vasilescu", Position.RB, speed=18, passing=15, finishing=10, tackling=16,
                  positioning=16, stamina=17, strength=14, vision=14),
        _outfield("G. Petrescu", Position.CDM, speed=14, passing=17, finishing=10, tackling=17,
                  positioning=17, stamina=17, strength=15, vision=16),
        _outfield("S. Ionescu", Position.CM, speed=15, passing=18, finishing=13, tackling=14,
                  positioning=15, stamina=16, strength=13, vision=18),
        _outfield("D. Radu", Position.CM, speed=15, passing=17, finishing=12, tackling=15,
                  positioning=15, stamina=17, strength=14, vision=17),
        _outfield("T. Enache", Position.LW, speed=19, passing=15, finishing=16, tackling=8,
                  positioning=14, stamina=16, strength=11, vision=15),
        _outfield("V. Marin", Position.ST, speed=17, passing=13, finishing=19, tackling=6,
                  positioning=17, stamina=15, strength=15, vision=14),
        _outfield("B. Constantin", Position.RW, speed=18, passing=15, finishing=15, tackling=8,
                  positioning=14, stamina=16, strength=11, vision=15),
    ],
)


MEDIUM_TEAM = Team(
    name="CS Speranta",
    formation=FormationType.F_442,
    tactics=TacticalInstructions(),
    players=[
        _gk("F. Neagu", speed=9, passing=11, reflexes=13, placement=13,
            positioning=12, stamina=12, strength=12, vision=10),
        _outfield("P. Oprea", Position.LB, speed=13, passing=11, finishing=7, tackling=12,
                  positioning=12, stamina=13, strength=11, vision=10),
        _outfield("L. Stanciu", Position.CB, speed=10, passing=11, finishing=5, tackling=13,
                  positioning=13, stamina=12, strength=13, vision=10),
        _outfield("H. Matei", Position.CB, speed=10, passing=10, finishing=5, tackling=13,
                  positioning=13, stamina=11, strength=14, vision=9),
        _outfield("N. Popescu", Position.RB, speed=13, passing=11, finishing=7, tackling=12,
                  positioning=12, stamina=13, strength=11, vision=10),
        _outfield("E. Marinescu", Position.LM, speed=14, passing=12, finishing=10, tackling=9,
                  positioning=11, stamina=13, strength=10, vision=12),
        _outfield("O. Ciobanu", Position.CM, speed=11, passing=13, finishing=9, tackling=11,
                  positioning=12, stamina=13, strength=11, vision=13),
        _outfield("S. Anghel", Position.CM, speed=11, passing=13, finishing=9, tackling=11,
                  positioning=12, stamina=13, strength=11, vision=13),
        _outfield("I. Lungu", Position.RM, speed=14, passing=12, finishing=10, tackling=9,
                  positioning=11, stamina=13, strength=10, vision=12),
        _outfield("A. Dobre", Position.ST, speed=13, passing=10, finishing=14, tackling=6,
                  positioning=13, stamina=12, strength=12, vision=10),
        _outfield("C. Iordache", Position.ST, speed=13, passing=10, finishing=13, tackling=6,
                  positioning=13, stamina=12, strength=12, vision=10),
    ],
)


WEAK_TEAM = Team(
    name="AS Fulger",
    formation=FormationType.F_4231,
    tactics=TacticalInstructions(mentality=Mentality.DEFENSIVE, pressing=Pressing.LOW),
    players=[
        _gk("M. Croitoru", speed=6, passing=7, reflexes=9, placement=8,
            positioning=8, stamina=9, strength=8, vision=6),
        _outfield("V. Nistor", Position.LB, speed=9, passing=7, finishing=4, tackling=8,
                  positioning=7, stamina=9, strength=7, vision=6),
        _outfield("D. Filip", Position.CB, speed=6, passing=7, finishing=3, tackling=9,
                  positioning=9, stamina=8, strength=9, vision=6),
        _outfield("A. Pavel", Position.CB, speed=6, passing=6, finishing=3, tackling=9,
                  positioning=8, stamina=8, strength=10, vision=5),
        _outfield("R. Coman", Position.RB, speed=9, passing=7, finishing=4, tackling=8,
                  positioning=7, stamina=9, strength=7, vision=6),
        _outfield("T. Grigore", Position.CDM, speed=7, passing=8, finishing=5, tackling=9,
                  positioning=8, stamina=9, strength=8, vision=8),
        _outfield("S. Barbu", Position.CDM, speed=7, passing=8, finishing=5, tackling=9,
                  positioning=8, stamina=9, strength=8, vision=8),
        _outfield("B. Dumitrescu", Position.LM, speed=10, passing=8, finishing=6, tackling=5,
                  positioning=6, stamina=9, strength=6, vision=7),
        _outfield("F. Necula", Position.CAM, speed=8, passing=9, finishing=8, tackling=5,
                  positioning=7, stamina=8, strength=6, vision=10),
        _outfield("G. Stoica", Position.RM, speed=10, passing=8, finishing=6, tackling=5,
                  positioning=6, stamina=9, strength=6, vision=7),
        _outfield("I. Mocanu", Position.ST, speed=9, passing=6, finishing=10, tackling=3,
                  positioning=8, stamina=8, strength=8, vision=6),
    ],
)


ALL_FIXTURE_TEAMS = [STRONG_TEAM, MEDIUM_TEAM, WEAK_TEAM]


def mirror_team(team: Team, name_suffix: str = " (oaspete)") -> Team:

    import dataclasses

    return dataclasses.replace(team, name=team.name + name_suffix)


def weaken_team(team: Team, delta: int = 4, name_suffix: str = " B") -> Team:

    import dataclasses

    def _shift(attrs):
        shifted = {k: max(1, min(20, v - delta)) for k, v in dataclasses.asdict(attrs).items()}
        return type(attrs)(**shifted)

    new_players = [dataclasses.replace(p, attributes=_shift(p.attributes)) for p in team.players]
    return dataclasses.replace(team, name=team.name + name_suffix, players=new_players)
