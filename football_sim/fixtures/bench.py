

import random

from football_sim.models import GoalkeeperAttributes, OutfieldAttributes, Player, Position, Team


BENCH_PLAN = [
    ("GK", Position.GK),
    ("DEF", Position.CB), ("DEF", Position.LB),
    ("MID", Position.CM), ("MID", Position.CDM),
    ("ATT", Position.ST), ("ATT", Position.RW),
]


def generate_bench(team: Team, seed: int) -> list[Player]:

    rng = random.Random(seed)
    outfield = [p for p in team.players if p.position != Position.GK]
    avg = sum(
        (p.attributes.speed + p.attributes.passing + p.attributes.positioning
         + p.attributes.stamina + p.attributes.strength + p.attributes.vision) / 6
        for p in outfield
    ) / len(outfield)

    bench = []
    for i, (_, pos) in enumerate(BENCH_PLAN):
        base = max(6.0, min(16.0, avg - rng.uniform(2, 5)))

        def jitter() -> int:
            return max(1, min(20, round(base + rng.uniform(-2, 2))))

        if pos == Position.GK:
            attrs = GoalkeeperAttributes(
                speed=jitter(), passing=jitter(), reflexes=jitter(), placement=jitter(),
                positioning=jitter(), stamina=jitter(), strength=jitter(), vision=jitter(),
            )
        else:
            attrs = OutfieldAttributes(
                speed=jitter(), passing=jitter(), finishing=jitter(), tackling=jitter(),
                positioning=jitter(), stamina=jitter(), strength=jitter(), vision=jitter(),
            )
        bench.append(Player(name=f"Rezerva {i + 1}", position=pos, attributes=attrs))
    return bench
