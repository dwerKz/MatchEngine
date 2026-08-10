

from enum import Enum

from .player import Position


class FormationType(str, Enum):
    F_442 = "4-4-2"
    F_433 = "4-3-3"
    F_4231 = "4-2-3-1"
    F_352 = "3-5-2"


FORMATION_SLOTS: dict[FormationType, list[Position]] = {
    FormationType.F_442: [
        Position.GK,
        Position.LB, Position.CB, Position.CB, Position.RB,
        Position.LM, Position.CM, Position.CM, Position.RM,
        Position.ST, Position.ST,
    ],
    FormationType.F_433: [
        Position.GK,
        Position.LB, Position.CB, Position.CB, Position.RB,
        Position.CDM, Position.CM, Position.CM,
        Position.LW, Position.ST, Position.RW,
    ],
    FormationType.F_4231: [
        Position.GK,
        Position.LB, Position.CB, Position.CB, Position.RB,
        Position.CDM, Position.CDM,
        Position.LM, Position.CAM, Position.RM,
        Position.ST,
    ],
    FormationType.F_352: [
        Position.GK,
        Position.CB, Position.CB, Position.CB,
        Position.LWB, Position.CM, Position.CM, Position.CM, Position.RWB,
        Position.ST, Position.ST,
    ],
}


def slots_for(formation: FormationType) -> list[Position]:

    return FORMATION_SLOTS[formation]
