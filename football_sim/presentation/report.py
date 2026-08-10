

import random

from football_sim.engine.match_loop import MatchResult
from football_sim.presentation.commentary import generate_match_commentary
from football_sim.presentation.statistics import MatchStatistics, compute_match_statistics

_STAT_ROWS = [
    ("Posesie", "possession_pct", "%.1f%%"),
    ("Suturi", "shots", "%d"),
    ("Suturi pe poarta", "shots_on_target", "%d"),
    ("Cornere", "corners", "%d"),
    ("Faulturi", "fouls", "%d"),
    ("Cartonase galbene", "yellow_cards", "%d"),
    ("Cartonase rosii", "red_cards", "%d"),
    ("Accidentari", "injuries", "%d"),
]


def format_stats_table(stats: MatchStatistics) -> list[str]:
    label_width = max(len(label) for label, _, _ in _STAT_ROWS) + 2
    col_width = max(len(stats.home.team_name), len(stats.away.team_name), 10) + 2

    lines = [f"{'':<{label_width}}{stats.home.team_name:>{col_width}}{stats.away.team_name:>{col_width}}"]
    for label, attr, fmt in _STAT_ROWS:
        home_value = fmt % getattr(stats.home, attr)
        away_value = fmt % getattr(stats.away, attr)
        lines.append(f"{label:<{label_width}}{home_value:>{col_width}}{away_value:>{col_width}}")
    return lines


def format_match_report(result: MatchResult, notable_only: bool = True, rng: random.Random | None = None) -> str:

    rng = rng or random.Random()
    stats = compute_match_statistics(result)
    commentary = generate_match_commentary(result.events, notable_only=notable_only, rng=rng)

    lines = [
        f"{result.home_team.name} {result.home_score} - {result.away_score} {result.away_team.name}",
        f"(prelungiri: repriza 1 +{result.first_half_stoppage}', repriza 2 +{result.second_half_stoppage}')",
        "",
        "--- Comentariu ---",
        *commentary,
        "",
        "--- Statistici ---",
        *format_stats_table(stats),
    ]
    return "\n".join(lines)
