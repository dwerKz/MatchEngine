

from dataclasses import dataclass
from enum import Enum


ATTRIBUTE_MIN = 1
ATTRIBUTE_MAX = 20


class Position(str, Enum):


    GK = "GK"
    CB = "CB"
    LB = "LB"
    RB = "RB"
    LWB = "LWB"
    RWB = "RWB"
    CDM = "CDM"
    CM = "CM"
    CAM = "CAM"
    LM = "LM"
    RM = "RM"
    LW = "LW"
    RW = "RW"
    ST = "ST"


def _validate_attribute(name: str, value: int) -> None:
    if not isinstance(value, int) or isinstance(value, bool):
        raise TypeError(
            f"Atributul '{name}'={value!r} trebuie sa fie int, am primit {type(value).__name__}."
        )
    if not (ATTRIBUTE_MIN <= value <= ATTRIBUTE_MAX):
        raise ValueError(
            f"Atributul '{name}'={value} este in afara scalei {ATTRIBUTE_MIN}-{ATTRIBUTE_MAX}."
        )


@dataclass(frozen=True)
class OutfieldAttributes:


    speed: int
    passing: int
    finishing: int
    tackling: int
    positioning: int
    stamina: int
    strength: int
    vision: int

    def __post_init__(self) -> None:
        for name, value in self.__dict__.items():
            _validate_attribute(name, value)


@dataclass(frozen=True)
class GoalkeeperAttributes:


    speed: int
    passing: int
    reflexes: int
    placement: int
    positioning: int
    stamina: int
    strength: int
    vision: int

    def __post_init__(self) -> None:
        for name, value in self.__dict__.items():
            _validate_attribute(name, value)


@dataclass(frozen=True)
class Player:
    name: str
    position: Position
    attributes: "OutfieldAttributes | GoalkeeperAttributes"

    def __post_init__(self) -> None:
        is_gk_position = self.position == Position.GK
        is_gk_attributes = isinstance(self.attributes, GoalkeeperAttributes)

        if is_gk_position and not is_gk_attributes:
            raise ValueError(
                f"'{self.name}' joaca pe postul de portar dar are atribute de jucator de camp."
            )
        if not is_gk_position and is_gk_attributes:
            raise ValueError(
                f"'{self.name}' joaca pe postul {self.position.value} (jucator de camp) "
                "dar are atribute de portar."
            )
