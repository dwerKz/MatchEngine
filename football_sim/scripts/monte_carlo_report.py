

import sys

from football_sim.engine import run_monte_carlo
from football_sim.fixtures import MEDIUM_TEAM, STRONG_TEAM, WEAK_TEAM, mirror_team, weaken_team


def _print_report(home_team, away_team, label: str, n: int) -> None:
    result = run_monte_carlo(home_team, away_team, n=n, seed=2026)

    print(f"=== {label}: {home_team.name} vs {away_team.name} (prima echipa = gazda), N={n} ===")
    print(
        f"  victorie gazda: {result.home_win_pct:5.1f}%   "
        f"egal: {result.draw_pct:5.1f}%   "
        f"victorie oaspete: {result.away_win_pct:5.1f}%"
    )
    print(
        f"  medie goluri: {result.average_total_goals:.2f}/meci total "
        f"({result.average_home_goals:.2f} gazda, {result.average_away_goals:.2f} oaspete)"
    )
    print("  cele mai frecvente 8 scoruri exacte:")
    for (home_goals, away_goals), count in result.most_common_scorelines(top=8):
        pct = 100 * count / n
        print(f"    {home_goals}-{away_goals}   {count:4} / {n}   ({pct:4.1f}%)")
    print()


def main(n: int = 1000) -> None:
    _print_report(MEDIUM_TEAM, mirror_team(MEDIUM_TEAM), "Echipe egale", n)
    _print_report(MEDIUM_TEAM, weaken_team(MEDIUM_TEAM, delta=2), "Diferenta mica de rating", n)
    _print_report(STRONG_TEAM, WEAK_TEAM, "Diferenta mare de rating", n)

    print("Repere reale pentru comparatie manuala:")
    print("  echipe egale:  gazda ~45%, egal ~25-27%, oaspete ~28-30%, ~2.5-2.8 goluri/meci total")
    print("  diferenta mare: echipa mult mai slaba castiga rar, dar nu niciodata")


if __name__ == "__main__":
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 1000
    main(n)
