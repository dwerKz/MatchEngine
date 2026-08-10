

import random
from collections import Counter

from football_sim.engine import (
    EventType,
    MatchState,
    Zone,
    compute_effective_ratings,
    compute_team_ratings,
    decide_next_event,
    generate_match_noise,
)
from football_sim.fixtures import MEDIUM_TEAM, STRONG_TEAM, WEAK_TEAM

N_TRIALS = 1000


def _report_for_zone(zone: Zone, poss_team, poss_ratings, other_team, other_ratings, n: int = N_TRIALS) -> None:
    state = MatchState(
        zone=zone, possession_team=poss_team, possession_ratings=poss_ratings,
        other_team=other_team, other_ratings=other_ratings,
    )
    rng = random.Random(42)

    events = Counter()
    shot_outcomes = Counter()

    for _ in range(n):
        outcome = decide_next_event(state, rng)
        events[outcome.event_type] += 1
        if outcome.event_type == EventType.SHOT:
            if not outcome.shot.on_target:
                shot_outcomes["pe langa poarta"] += 1
            elif outcome.shot.goal:
                shot_outcomes["gol"] += 1
            else:
                shot_outcomes["aparat de portar"] += 1

    print(f"  zona: {zone.value}  (posesie: {poss_team.name})")
    for event_type, count in events.most_common():
        print(f"    {event_type.value:20} {count:4} / {n}   ({100 * count / n:5.1f}%)")
    if shot_outcomes:
        total_shots = sum(shot_outcomes.values())
        print(f"    din care {total_shots} suturi:")
        for outcome, count in shot_outcomes.most_common():
            print(f"      {outcome:20} {count:4} / {total_shots}   ({100 * count / total_shots:5.1f}%)")
    print()


def _report_for_matchup(home_team, away_team, label: str) -> None:
    print(f"=== {label}: {home_team.name} (gazda) vs {away_team.name} (oaspete) ===")

    setup_rng = random.Random(7)
    home_noise = generate_match_noise(setup_rng)
    away_noise = generate_match_noise(setup_rng)

    home_ratings = compute_effective_ratings(compute_team_ratings(home_team), is_home=True, match_noise=home_noise)
    away_ratings = compute_effective_ratings(compute_team_ratings(away_team), is_home=False, match_noise=away_noise)

    print(
        f"  ratinguri efective {home_team.name}: atac={home_ratings.attack:.1f} "
        f"mijloc={home_ratings.midfield:.1f} aparare={home_ratings.defense:.1f} posesie={home_ratings.possession:.1f}"
    )
    print(
        f"  ratinguri efective {away_team.name}: atac={away_ratings.attack:.1f} "
        f"mijloc={away_ratings.midfield:.1f} aparare={away_ratings.defense:.1f} posesie={away_ratings.possession:.1f}"
    )
    print()

    for zone in (Zone.DEFENSE, Zone.MIDFIELD, Zone.ATTACK):
        _report_for_zone(zone, home_team, home_ratings, away_team, away_ratings)


if __name__ == "__main__":
    _report_for_matchup(STRONG_TEAM, WEAK_TEAM, "Meci dezechilibrat")
    _report_for_matchup(MEDIUM_TEAM, MEDIUM_TEAM, "Meci intre echipe identice (doar avantajul de teren propriu decide)")
