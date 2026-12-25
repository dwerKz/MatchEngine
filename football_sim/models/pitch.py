from enum import Enum


class Zone(str, Enum):
    DEFENSE = "aparare"
    MIDFIELD = "mijloc"
    ATTACK = "atac"


class EventType(str, Enum):
    POSSESSION_CHANGE = "schimbare_posesie"
    ADVANCE = "avans"
    SHOT = "sut"
    FOUL = "faul"
    CORNER = "corner"
    PENALTY = "penalty"
