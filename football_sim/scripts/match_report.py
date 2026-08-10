

import sys

from football_sim.engine import EventType, simulate_match
from football_sim.fixtures import STRONG_TEAM, WEAK_TEAM


def _describe(event) -> str:
    outcome = event.outcome
    team = outcome.acting_team.name
    player = f" ({outcome.player.name})" if outcome.player else ""
    tag = " [CARTONAS GALBEN]" if event.yellow_card else ""
    if event.red_card:
        tag = " [CARTONAS ROSU - al 2-lea galben]" if event.second_yellow else " [CARTONAS ROSU DIRECT]"
    if event.injury:
        tag += " [ACCIDENTARE]"

    if outcome.event_type == EventType.SHOT and outcome.shot is not None:
        if outcome.shot.goal:
            detail = "GOL!"
        elif outcome.shot.on_target:
            detail = f"sut aparat de {outcome.shot.goalkeeper.name}"
        else:
            detail = "sut pe langa poarta"
        return f"{team}{player}: sut -> {detail}{tag}"

    return f"{team}{player}: {outcome.event_type.value}{tag}"


def main(seed: int = 0) -> None:
    result = simulate_match(STRONG_TEAM, WEAK_TEAM, seed=seed)

    print(f"{result.home_team.name} vs {result.away_team.name}  (seed={seed})")
    print(f"prelungiri: repriza 1 +{result.first_half_stoppage}', repriza 2 +{result.second_half_stoppage}'")
    print()

    for event in result.events:

        if (
            event.outcome.event_type in (EventType.SHOT, EventType.FOUL, EventType.CORNER)
            or event.yellow_card or event.red_card or event.injury
        ):
            print(f"  {event.minute_label:>6}  {_describe(event)}")

    print()
    print(f"SCOR FINAL: {result.home_team.name} {result.home_score} - {result.away_score} {result.away_team.name}")
    print(f"total evenimente in jurnal: {len(result.events)}")


if __name__ == "__main__":
    seed = int(sys.argv[1]) if len(sys.argv) > 1 else 0
    main(seed)
