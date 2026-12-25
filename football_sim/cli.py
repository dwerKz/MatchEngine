

import argparse
import os
import dataclasses
import random
import time

from football_sim.engine import (
    DEFAULT_TRIALS,
    EventType,
    TacticChange,
    compute_team_ratings,
    run_monte_carlo,
    simulate_match,
    season_odds,
    simulate_season,
)
from football_sim.engine.ratings import ATTACK_POSITIONS, DEFENSE_POSITIONS, MIDFIELD_POSITIONS
from football_sim.models import (
    DefensiveLine,
    FormationType,
    Mentality,
    Position,
    Pressing,
    TacticalInstructions,
    Team,
    Tempo,
    Width,
    slots_for,
)
from football_sim.presentation import (
    compute_match_statistics,
    find_first_goal,
    format_event_debug,
    format_stats_table,
    generate_match_commentary,
)
from football_sim.teams import LEAGUE_20
from football_sim.teams import TEAMS as TEAM_CHOICES

_CATEGORY_ORDER = {
    **{p: 0 for p in DEFENSE_POSITIONS},
    **{p: 1 for p in MIDFIELD_POSITIONS},
    **{p: 2 for p in ATTACK_POSITIONS},
}


def remap_formation(team: Team, new_formation: FormationType) -> Team:

    if team.formation == new_formation:
        return team

    gk = next(p for p in team.players if p.position == Position.GK)
    outfield_sorted = sorted(
        (p for p in team.players if p.position != Position.GK),
        key=lambda p: (_CATEGORY_ORDER[p.position], p.name),
    )
    new_slots = [pos for pos in slots_for(new_formation) if pos != Position.GK]

    remapped = [gk] + [
        dataclasses.replace(player, position=new_position)
        for player, new_position in zip(outfield_sorted, new_slots)
    ]
    return dataclasses.replace(team, players=remapped, formation=new_formation)


def _resolve_tactics(base: TacticalInstructions, mentality, pressing, tempo, width, defensive_line) -> TacticalInstructions:
    return TacticalInstructions(
        mentality=Mentality(mentality) if mentality else base.mentality,
        pressing=Pressing(pressing) if pressing else base.pressing,
        tempo=Tempo(tempo) if tempo else base.tempo,
        width=Width(width) if width else base.width,
        defensive_line=DefensiveLine(defensive_line) if defensive_line else base.defensive_line,
    )


def _build_team(team_key, formation, mentality, pressing, tempo, width, defensive_line) -> Team:
    team = TEAM_CHOICES[team_key]
    if formation:
        team = remap_formation(team, FormationType(formation))
    new_tactics = _resolve_tactics(team.tactics, mentality, pressing, tempo, width, defensive_line)
    if new_tactics != team.tactics:
        team = dataclasses.replace(team, tactics=new_tactics)
    return team


def _team_from_args(args: argparse.Namespace, side: str) -> Team:
    return _build_team(
        getattr(args, side),
        getattr(args, f"{side}_formation"),
        getattr(args, f"{side}_mentality"),
        getattr(args, f"{side}_pressing"),
        getattr(args, f"{side}_tempo"),
        getattr(args, f"{side}_width"),
        getattr(args, f"{side}_defensive_line"),
    )


def _add_team_args(parser: argparse.ArgumentParser, side: str, default: str) -> None:
    role = "gazda" if side == "home" else "oaspete"
    parser.add_argument(f"--{side}", choices=list(TEAM_CHOICES), default=default,
                         help=f"echipa {role} (implicit: {default})")
    parser.add_argument(f"--{side}-formation", choices=[f.value for f in FormationType], default=None,
                         help="formatie (implicit: cea din fixture; vezi remap_formation - aproximare)")
    parser.add_argument(f"--{side}-mentality", choices=[m.value for m in Mentality], default=None)
    parser.add_argument(f"--{side}-pressing", choices=[p.value for p in Pressing], default=None)
    parser.add_argument(f"--{side}-tempo", choices=[t.value for t in Tempo], default=None)
    parser.add_argument(f"--{side}-width", choices=[w.value for w in Width], default=None)
    parser.add_argument(f"--{side}-defensive-line", choices=[d.value for d in DefensiveLine], default=None)


def _add_tactic_change_args(parser: argparse.ArgumentParser, side: str) -> None:
    role = "gazda" if side == "home" else "oaspete"
    parser.add_argument(f"--{side}-change-minute", type=float, default=None,
                         help=f"minutul (0-90+) la care {role} isi schimba tactica")
    parser.add_argument(f"--{side}-change-mentality", choices=[m.value for m in Mentality], default=None)
    parser.add_argument(f"--{side}-change-pressing", choices=[p.value for p in Pressing], default=None)
    parser.add_argument(f"--{side}-change-tempo", choices=[t.value for t in Tempo], default=None)
    parser.add_argument(f"--{side}-change-width", choices=[w.value for w in Width], default=None)
    parser.add_argument(f"--{side}-change-defensive-line", choices=[d.value for d in DefensiveLine], default=None)


def _build_tactic_change(args: argparse.Namespace, side: str, base_tactics: TacticalInstructions) -> TacticChange | None:
    minute = getattr(args, f"{side}_change_minute")
    if minute is None:
        return None
    new_tactics = _resolve_tactics(
        base_tactics,
        getattr(args, f"{side}_change_mentality"),
        getattr(args, f"{side}_change_pressing"),
        getattr(args, f"{side}_change_tempo"),
        getattr(args, f"{side}_change_width"),
        getattr(args, f"{side}_change_defensive_line"),
    )
    return TacticChange(minute=minute, side=side, tactics=new_tactics)


def cmd_season(args: argparse.Namespace) -> None:
    if args.seasons == 1:
        print(f"\n{'':>3} {'Echipa':22} {'M':>3} {'V':>3} {'E':>3} {'I':>3} {'GM':>4} {'GP':>4} {'Pct':>4}")
        for place, row in enumerate(simulate_season(LEAGUE_20, seed=args.seed), start=1):
            print(
                f"{place:>3} {row.team:22} {row.played:>3} {row.won:>3} {row.drawn:>3} {row.lost:>3} "
                f"{row.goals_for:>4} {row.goals_against:>4} {row.points:>4}"
            )
        return
    print(f"\n  {args.seasons} sezoane, {args.jobs} procese...")
    print(f"\n  {'Echipa':22} {'Titlu %':>8} {'Top 4 %':>8} {'Puncte':>7}")
    for odds in season_odds(LEAGUE_20, args.seasons, seed=args.seed, jobs=args.jobs):
        print(f"  {odds.team:22} {odds.title_pct:>8.1f} {odds.top_four_pct:>8.1f} {odds.average_points:>7.1f}")


def _positive_int(text: str) -> int:
    value = int(text)
    if value < 1:
        raise argparse.ArgumentTypeError("trebuie sa fie cel putin 1")
    return value


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="football_sim.cli", description="Demo CLI pentru motorul de simulare fotbal.")
    subparsers = parser.add_subparsers(dest="command", required=True)

    subparsers.add_parser("teams", help="afiseaza echipele disponibile din fixtures")

    match_parser = subparsers.add_parser("match", help="simuleaza un singur meci")
    _add_team_args(match_parser, "home", default="atlas")
    _add_team_args(match_parser, "away", default="fulger")
    _add_tactic_change_args(match_parser, "home")
    _add_tactic_change_args(match_parser, "away")
    match_parser.add_argument("--seed", type=int, default=None, help="seed pentru reproductibilitate (meci + comentariu)")
    match_parser.add_argument("--full", action="store_true", help="comentariu complet, inclusiv avansuri/recuperari banale")
    match_parser.add_argument("--live", action="store_true", help="pauza scurta intre evenimente, pentru efect live")
    match_parser.add_argument("--live-delay", type=float, default=0.4, help="pauza in secunde in modul --live (implicit 0.4)")
    match_parser.add_argument(
        "--debug", default=None, metavar="INDEX|goal",
        help="arata ce ratinguri/probabilitati au intrat in formula pentru un eveniment: "
             "index numeric (0-based, in jurnalul complet) sau 'goal' pentru primul gol al meciului",
    )

    season_parser = subparsers.add_parser(
        "season", help="simuleaza un campionat tur-retur cu cele 20 de cluburi"
    )
    season_parser.add_argument("-n", "--seasons", type=_positive_int, default=1,
                               help="1 afiseaza clasamentul; mai multe afiseaza sansele la titlu")
    season_parser.add_argument("--seed", type=int, default=None)
    season_parser.add_argument("--jobs", type=_positive_int, default=os.cpu_count() or 1,
                               help="procese in paralel")

    mc_parser = subparsers.add_parser("montecarlo", help="ruleaza acelasi meci de N ori si agrega rezultatele")
    _add_team_args(mc_parser, "home", default="atlas")
    _add_team_args(mc_parser, "away", default="fulger")
    mc_parser.add_argument("-n", "--trials", type=_positive_int, default=DEFAULT_TRIALS, help=f"numar de simulari (implicit {DEFAULT_TRIALS})")
    mc_parser.add_argument("--seed", type=int, default=None, help="seed master pentru reproductibilitate")
    mc_parser.add_argument("--top", type=int, default=8, help="cate scoruri exacte sa afiseze (implicit 8)")

    return parser


def cmd_teams() -> None:
    print("Echipe disponibile:")
    for key, team in TEAM_CHOICES.items():
        r = compute_team_ratings(team)
        print(
            f"  {key:10} {team.name:14} {team.formation.value:8} "
            f"atac={r.attack:5.1f} mijloc={r.midfield:5.1f} aparare={r.defense:5.1f} posesie={r.possession:5.1f}  "
            f"({team.tactics.mentality.value}/{team.tactics.pressing.value})"
        )


def _print_tactics_line(label: str, team: Team) -> None:
    t = team.tactics
    print(f"  {label}: {team.name} ({team.formation.value}) — {t.mentality.value}/{t.pressing.value}/"
          f"{t.tempo.value}/{t.width.value}/{t.defensive_line.value}")


def _resolve_debug_target(events, spec: str):
    if spec == "goal":
        return find_first_goal(events)
    try:
        index = int(spec)
    except ValueError:
        return None
    return events[index] if 0 <= index < len(events) else None


def cmd_match(args: argparse.Namespace) -> None:
    home_team = _team_from_args(args, "home")
    away_team = _team_from_args(args, "away")

    tactic_changes = []
    home_change = _build_tactic_change(args, "home", home_team.tactics)
    if home_change:
        tactic_changes.append(home_change)
    away_change = _build_tactic_change(args, "away", away_team.tactics)
    if away_change:
        tactic_changes.append(away_change)

    print(f"{home_team.name} vs {away_team.name}")
    _print_tactics_line("gazda  ", home_team)
    _print_tactics_line("oaspete", away_team)
    for change in tactic_changes:
        team = home_team if change.side == "home" else away_team
        t = change.tactics
        print(
            f"  (schimbare la minutul {change.minute:.0f}': {team.name} -> "
            f"{t.mentality.value}/{t.pressing.value}/{t.tempo.value}/{t.width.value}/{t.defensive_line.value})"
        )
    if args.seed is not None:
        print(f"  seed={args.seed}")
    print()

    result = simulate_match(home_team, away_team, seed=args.seed, tactic_changes=tactic_changes)
    commentary_rng = random.Random(args.seed)
    commentary = generate_match_commentary(result.events, notable_only=not args.full, rng=commentary_rng)

    print("--- Comentariu ---")
    for line in commentary:
        print(line)
        if args.live:
            time.sleep(args.live_delay)

    print()
    print(f"SCOR FINAL: {result.home_team.name} {result.home_score} - {result.away_score} {result.away_team.name}")
    print(f"(prelungiri: repriza 1 +{result.first_half_stoppage}', repriza 2 +{result.second_half_stoppage}')")
    print()
    print("--- Statistici ---")
    stats = compute_match_statistics(result)
    for line in format_stats_table(stats):
        print(line)

    for team, sent_off, injured, on_pitch in (
        (home_team, result.home_players_sent_off, result.home_players_injured, result.home_players_on_pitch),
        (away_team, result.away_players_sent_off, result.away_players_injured, result.away_players_on_pitch),
    ):
        parts = [
            f"{label} {', '.join(sorted(names))}"
            for label, names in (("eliminati:", sent_off), ("accidentati:", injured))
            if names
        ]
        if parts:
            print(f"\n  {team.name}: {'; '.join(parts)}; a terminat cu {on_pitch} jucatori")

    if args.debug is not None:
        target = _resolve_debug_target(result.events, args.debug)
        print()
        if target is None:
            print(f"(nu s-a gasit eveniment pentru --debug {args.debug!r})")
        else:
            print(format_event_debug(target))


def cmd_montecarlo(args: argparse.Namespace) -> None:
    home_team = _team_from_args(args, "home")
    away_team = _team_from_args(args, "away")

    seed_text = f", seed={args.seed}" if args.seed is not None else ""
    print(f"Monte Carlo: {home_team.name} vs {away_team.name}, N={args.trials}{seed_text}")
    _print_tactics_line("gazda  ", home_team)
    _print_tactics_line("oaspete", away_team)
    print()

    result = run_monte_carlo(home_team, away_team, n=args.trials, seed=args.seed)

    label_width = max(len(home_team.name), len(away_team.name)) + 10
    print(f"  victorie {home_team.name:<{label_width}} {result.home_win_pct:5.1f}%")
    print(f"  {'egal':<{label_width + 9}} {result.draw_pct:5.1f}%")
    print(f"  victorie {away_team.name:<{label_width}} {result.away_win_pct:5.1f}%")
    print()
    print(
        f"  medie goluri: {result.average_total_goals:.2f}/meci total "
        f"({result.average_home_goals:.2f} gazda, {result.average_away_goals:.2f} oaspete)"
    )
    print()
    print(f"  cele mai frecvente {args.top} scoruri exacte:")
    for (home_goals, away_goals), count in result.most_common_scorelines(top=args.top):
        pct = 100 * count / args.trials
        print(f"    {home_goals}-{away_goals}   {count:5} / {args.trials}   ({pct:4.1f}%)")


def main(argv: list[str] | None = None) -> None:
    args = build_parser().parse_args(argv)
    if args.command == "teams":
        cmd_teams()
    elif args.command == "match":
        cmd_match(args)
    elif args.command == "montecarlo":
        cmd_montecarlo(args)
    elif args.command == "season":
        cmd_season(args)


if __name__ == "__main__":
    main()
