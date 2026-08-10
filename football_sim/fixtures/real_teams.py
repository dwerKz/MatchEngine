

from football_sim.fixtures.sample_teams import _gk, _outfield
from football_sim.models import (
    DefensiveLine,
    FormationType,
    Mentality,
    Position,
    Pressing,
    TacticalInstructions,
    Team,
    Tempo,
    Width,
)


FC_BARCELONA = Team(
    name="FC Barcelona",
    formation=FormationType.F_433,
    tactics=TacticalInstructions(
        mentality=Mentality.OFFENSIVE, pressing=Pressing.HIGH,
        tempo=Tempo.FAST, width=Width.NORMAL, defensive_line=DefensiveLine.HIGH,
    ),
    players=[
        _gk("J. Garcia", speed=11, passing=13, reflexes=16, placement=15,
            positioning=16, stamina=14, strength=14, vision=12),
        _outfield("A. Balde", Position.LB, speed=19, passing=14, finishing=10, tackling=15,
                  positioning=14, stamina=17, strength=12, vision=13),
        _outfield("R. Araujo", Position.CB, speed=16, passing=13, finishing=6, tackling=18,
                  positioning=17, stamina=16, strength=18, vision=12),
        _outfield("P. Cubarsi", Position.CB, speed=14, passing=15, finishing=5, tackling=17,
                  positioning=18, stamina=15, strength=14, vision=14),
        _outfield("J. Kounde", Position.RB, speed=17, passing=15, finishing=8, tackling=17,
                  positioning=16, stamina=16, strength=15, vision=13),
        _outfield("F. de Jong", Position.CDM, speed=14, passing=18, finishing=11, tackling=15,
                  positioning=16, stamina=17, strength=13, vision=17),
        _outfield("Pedri", Position.CM, speed=15, passing=19, finishing=13, tackling=12,
                  positioning=16, stamina=18, strength=10, vision=19),
        _outfield("Gavi", Position.CM, speed=16, passing=16, finishing=12, tackling=15,
                  positioning=14, stamina=19, strength=12, vision=15),
        _outfield("Raphinha", Position.LW, speed=18, passing=15, finishing=17, tackling=9,
                  positioning=15, stamina=16, strength=13, vision=15),
        _outfield("R. Lewandowski", Position.ST, speed=14, passing=14, finishing=20, tackling=5,
                  positioning=19, stamina=14, strength=16, vision=15),
        _outfield("Lamine Yamal", Position.RW, speed=18, passing=17, finishing=17, tackling=8,
                  positioning=16, stamina=15, strength=10, vision=18),
    ],
)


REAL_MADRID = Team(
    name="Real Madrid",
    formation=FormationType.F_433,
    tactics=TacticalInstructions(
        mentality=Mentality.OFFENSIVE, pressing=Pressing.MEDIUM,
        tempo=Tempo.NORMAL, width=Width.NORMAL, defensive_line=DefensiveLine.MEDIUM,
    ),
    players=[
        _gk("T. Courtois", speed=10, passing=13, reflexes=19, placement=17,
            positioning=18, stamina=15, strength=16, vision=12),
        _outfield("A. Carreras", Position.LB, speed=16, passing=13, finishing=8, tackling=15,
                  positioning=14, stamina=16, strength=13, vision=12),
        _outfield("E. Militao", Position.CB, speed=16, passing=13, finishing=6, tackling=17,
                  positioning=17, stamina=16, strength=17, vision=12),
        _outfield("A. Rudiger", Position.CB, speed=14, passing=13, finishing=5, tackling=18,
                  positioning=17, stamina=15, strength=18, vision=13),
        _outfield("D. Carvajal", Position.RB, speed=15, passing=15, finishing=9, tackling=17,
                  positioning=16, stamina=15, strength=14, vision=14),
        _outfield("A. Tchouameni", Position.CDM, speed=14, passing=16, finishing=10, tackling=18,
                  positioning=17, stamina=17, strength=17, vision=15),
        _outfield("F. Valverde", Position.CM, speed=18, passing=16, finishing=14, tackling=16,
                  positioning=15, stamina=19, strength=15, vision=15),
        _outfield("J. Bellingham", Position.CM, speed=16, passing=17, finishing=16, tackling=14,
                  positioning=17, stamina=18, strength=15, vision=17),
        _outfield("Vinicius Jr.", Position.LW, speed=20, passing=14, finishing=17, tackling=6,
                  positioning=16, stamina=16, strength=12, vision=15),
        _outfield("K. Mbappe", Position.ST, speed=20, passing=14, finishing=20, tackling=5,
                  positioning=18, stamina=15, strength=13, vision=15),
        _outfield("Rodrygo", Position.RW, speed=17, passing=15, finishing=16, tackling=8,
                  positioning=15, stamina=16, strength=12, vision=15),
    ],
)


MANCHESTER_CITY = Team(
    name="Manchester City",
    formation=FormationType.F_433,
    tactics=TacticalInstructions(
        mentality=Mentality.OFFENSIVE, pressing=Pressing.HIGH,
        tempo=Tempo.NORMAL, width=Width.WIDE, defensive_line=DefensiveLine.HIGH,
    ),
    players=[
        _gk("G. Donnarumma", speed=10, passing=14, reflexes=18, placement=16,
            positioning=17, stamina=14, strength=15, vision=13),
        _outfield("J. Gvardiol", Position.LB, speed=16, passing=15, finishing=8, tackling=16,
                  positioning=15, stamina=16, strength=15, vision=13),
        _outfield("Ruben Dias", Position.CB, speed=15, passing=15, finishing=6, tackling=18,
                  positioning=18, stamina=16, strength=16, vision=14),
        _outfield("J. Stones", Position.CB, speed=13, passing=16, finishing=6, tackling=16,
                  positioning=16, stamina=14, strength=14, vision=15),
        _outfield("Matheus Nunes", Position.RB, speed=16, passing=15, finishing=9, tackling=15,
                  positioning=14, stamina=17, strength=14, vision=13),
        _outfield("Rodri", Position.CDM, speed=13, passing=18, finishing=12, tackling=17,
                  positioning=18, stamina=17, strength=15, vision=18),
        _outfield("B. Silva", Position.CM, speed=15, passing=18, finishing=13, tackling=13,
                  positioning=15, stamina=17, strength=10, vision=18),
        _outfield("T. Reijnders", Position.CM, speed=15, passing=17, finishing=14, tackling=13,
                  positioning=15, stamina=17, strength=12, vision=16),
        _outfield("J. Doku", Position.LW, speed=20, passing=13, finishing=14, tackling=7,
                  positioning=13, stamina=16, strength=13, vision=13),
        _outfield("E. Haaland", Position.ST, speed=18, passing=11, finishing=20, tackling=5,
                  positioning=19, stamina=15, strength=19, vision=12),
        _outfield("P. Foden", Position.RW, speed=16, passing=16, finishing=16, tackling=10,
                  positioning=15, stamina=16, strength=11, vision=16),
    ],
)


REAL_FIXTURE_TEAMS = [FC_BARCELONA, REAL_MADRID, MANCHESTER_CITY]
