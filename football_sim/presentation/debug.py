

from football_sim.engine.match_loop import MatchEvent
from football_sim.engine.probability_engine import EventType


def format_event_debug(event: MatchEvent) -> str:

    debug = event.outcome.debug
    if debug is None:
        return f"{event.minute_label}: fara informatii de debug pentru acest eveniment."

    lines = [
        f"=== DEBUG eveniment {event.minute_label} ===",
        f"zona: {debug.zone.value}   posesie: {debug.possession_team_name}   fara posesie: {debug.other_team_name}",
        "",
        f"ratinguri {debug.possession_team_name} (CU posesia): "
        f"atac={debug.possession_ratings.attack:.1f}  mijloc={debug.possession_ratings.midfield:.1f}  "
        f"aparare={debug.possession_ratings.defense:.1f}  posesie={debug.possession_ratings.possession:.1f}",
        f"ratinguri {debug.other_team_name} (FARA posesie): "
        f"atac={debug.other_ratings.attack:.1f}  mijloc={debug.other_ratings.midfield:.1f}  "
        f"aparare={debug.other_ratings.defense:.1f}  posesie={debug.other_ratings.possession:.1f}",
        "",
        "probabilitatile calculate pentru fiecare eveniment posibil in acest punct:",
    ]

    for candidate_type, probability in sorted(debug.event_probabilities.items(), key=lambda kv: -kv[1]):
        marker = "  <- ALES" if candidate_type == debug.chosen_event_type else ""
        lines.append(f"  {candidate_type.value:20} {100 * probability:5.1f}%{marker}")

    if debug.chosen_event_type == EventType.SHOT and event.outcome.shot is not None:
        shot = event.outcome.shot
        lines += [
            "",
            f"sut: finalizare sutant={debug.shooter_finishing}  "
            f"pozitionare aparator={debug.defender_positioning if debug.defender_positioning is not None else '(fara aparator)'}",
            f"  probabilitate pe poarta: {100 * shot.on_target_probability:.1f}%  "
            f"-> {'PE POARTA' if shot.on_target else 'PE LANGA / BLOCAT'}",
        ]
        if shot.on_target and shot.save_probability is not None:
            lines += [
                f"  reflexe portar={debug.goalkeeper_reflexes}",
                f"  probabilitate aparare portar: {100 * shot.save_probability:.1f}%  "
                f"-> {'GOL' if shot.goal else 'APARAT'}",
            ]

    return "\n".join(lines)


def find_first_goal(events: list[MatchEvent]) -> MatchEvent | None:

    return next(
        (e for e in events if e.outcome.event_type == EventType.SHOT and e.outcome.shot and e.outcome.shot.goal),
        None,
    )
