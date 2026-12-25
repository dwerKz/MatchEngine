"""Generated reserves, modelled on the starters who play the same kind of role."""

import dataclasses
import random

from football_sim.engine.ratings import ATTACK_POSITIONS, DEFENSE_POSITIONS, MIDFIELD_POSITIONS
from football_sim.models import Player, Position, Team

BENCH_PLAN = [
    Position.GK, Position.CB, Position.LB, Position.CM, Position.CDM, Position.ST, Position.RW,
]
QUALITY_GAP = (0.5, 1.5)
POSITION_GROUPS = [{Position.GK}, DEFENSE_POSITIONS, MIDFIELD_POSITIONS, ATTACK_POSITIONS]


def position_group(position: Position) -> set:
    return next(group for group in POSITION_GROUPS if position in group)


def generate_bench(team: Team, seed: int) -> list[Player]:
    rng = random.Random(seed)
    bench = []
    for number, position in enumerate(BENCH_PLAN, start=1):
        peers = [p.attributes for p in team.players if p.position in position_group(position)]
        gap = rng.uniform(*QUALITY_GAP)
        values = {}
        for f in dataclasses.fields(peers[0]):
            average = sum(getattr(a, f.name) for a in peers) / len(peers)
            values[f.name] = max(1, min(20, round(average - gap + rng.uniform(-1, 1))))
        bench.append(Player(f"Rezerva {number}", position, type(peers[0])(**values)))
    return bench
