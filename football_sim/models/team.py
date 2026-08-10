

from collections import Counter
from dataclasses import dataclass, field

from .formation import FormationType, slots_for
from .player import Player
from .tactics import TacticalInstructions


@dataclass(frozen=True)
class Team:
    name: str
    players: list[Player]
    formation: FormationType
    tactics: TacticalInstructions = field(default_factory=TacticalInstructions)

    def __post_init__(self) -> None:
        if len(self.players) != 11:
            raise ValueError(
                f"Echipa '{self.name}' are {len(self.players)} jucatori, trebuie exact 11."
            )

        required = Counter(slots_for(self.formation))
        actual = Counter(p.position for p in self.players)

        if required != actual:
            missing = required - actual
            extra = actual - required
            details = []
            if missing:
                details.append(
                    "lipsesc: " + ", ".join(f"{count}x{pos.value}" for pos, count in missing.items())
                )
            if extra:
                details.append(
                    "in plus: " + ", ".join(f"{count}x{pos.value}" for pos, count in extra.items())
                )
            raise ValueError(
                f"Echipa '{self.name}' nu acopera sloturile formatiei {self.formation.value} "
                f"({'; '.join(details)})."
            )

        names = [p.name for p in self.players]
        if len(names) != len(set(names)):
            raise ValueError(f"Echipa '{self.name}' are jucatori cu nume duplicat.")
