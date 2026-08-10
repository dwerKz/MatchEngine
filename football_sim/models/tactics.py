

from dataclasses import dataclass
from enum import Enum


class Mentality(str, Enum):
    DEFENSIVE = "defensiva"
    BALANCED = "echilibrata"
    OFFENSIVE = "ofensiva"


class Pressing(str, Enum):
    LOW = "jos"
    MEDIUM = "mediu"
    HIGH = "inalt"


class Tempo(str, Enum):
    SLOW = "lent"
    NORMAL = "normal"
    FAST = "rapid"


class Width(str, Enum):
    NARROW = "ingust"
    NORMAL = "normal"
    WIDE = "lat"


class DefensiveLine(str, Enum):
    LOW = "joasa"
    MEDIUM = "medie"
    HIGH = "inalta"


@dataclass(frozen=True)
class TacticalInstructions:
    mentality: Mentality = Mentality.BALANCED
    pressing: Pressing = Pressing.MEDIUM
    tempo: Tempo = Tempo.NORMAL
    width: Width = Width.NORMAL
    defensive_line: DefensiveLine = DefensiveLine.MEDIUM
