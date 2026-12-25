

import itertools

import pytest

from football_sim.cli import main, remap_formation
from football_sim.teams import MEDIUM_TEAM, STRONG_TEAM, WEAK_TEAM
from football_sim.models import FormationType, Position


@pytest.mark.parametrize(
    "team,new_formation",
    list(itertools.product([STRONG_TEAM, MEDIUM_TEAM, WEAK_TEAM], list(FormationType))),
)
def test_remap_formation_always_produces_valid_team(team, new_formation):
    remapped = remap_formation(team, new_formation)
    assert remapped.formation == new_formation
    assert len(remapped.players) == 11
    assert sum(p.position == Position.GK for p in remapped.players) == 1


def test_remap_formation_to_same_formation_is_noop():
    remapped = remap_formation(STRONG_TEAM, STRONG_TEAM.formation)
    assert remapped is STRONG_TEAM


def test_remap_formation_keeps_goalkeeper_unchanged():
    remapped = remap_formation(STRONG_TEAM, FormationType.F_352)
    original_gk = next(p for p in STRONG_TEAM.players if p.position == Position.GK)
    new_gk = next(p for p in remapped.players if p.position == Position.GK)
    assert original_gk.name == new_gk.name
    assert original_gk.attributes == new_gk.attributes


def test_remap_formation_preserves_all_player_names():
    remapped = remap_formation(STRONG_TEAM, FormationType.F_4231)
    assert {p.name for p in remapped.players} == {p.name for p in STRONG_TEAM.players}


def test_teams_command_lists_all_fixtures(capsys):
    main(["teams"])
    out = capsys.readouterr().out
    assert "atlas" in out
    assert "speranta" in out
    assert "fulger" in out


def test_match_command_runs_with_defaults(capsys):
    main(["match", "--seed", "1"])
    out = capsys.readouterr().out
    assert "FC Atlas" in out
    assert "AS Fulger" in out
    assert "SCOR FINAL" in out
    assert "--- Statistici ---" in out


def test_match_command_same_seed_produces_identical_output(capsys):
    main(["match", "--seed", "42"])
    out_a = capsys.readouterr().out
    main(["match", "--seed", "42"])
    out_b = capsys.readouterr().out
    assert out_a == out_b


def test_match_command_respects_team_selection(capsys):
    main(["match", "--home", "speranta", "--away", "atlas", "--seed", "1"])
    out = capsys.readouterr().out
    assert "CS Speranta vs FC Atlas" in out


def test_match_command_formation_override_is_reflected_in_output(capsys):
    main(["match", "--home", "speranta", "--home-formation", "3-5-2", "--seed", "1"])
    out = capsys.readouterr().out
    assert "CS Speranta (3-5-2)" in out


def test_match_command_tactics_override_is_reflected_in_output(capsys):
    main(["match", "--home", "fulger", "--home-mentality", "ofensiva", "--seed", "1"])
    out = capsys.readouterr().out
    assert "ofensiva" in out.splitlines()[1]


def test_match_command_full_produces_more_lines_than_default(capsys):
    main(["match", "--seed", "5", "--full"])
    full_lines = len(capsys.readouterr().out.splitlines())
    main(["match", "--seed", "5"])
    default_lines = len(capsys.readouterr().out.splitlines())
    assert full_lines > default_lines


def test_match_command_live_mode_with_zero_delay_completes(capsys):
    main(["match", "--seed", "1", "--live", "--live-delay", "0"])
    out = capsys.readouterr().out
    assert "SCOR FINAL" in out


def test_montecarlo_command_runs_and_reports_percentages(capsys):
    main(["montecarlo", "-n", "50", "--seed", "1"])
    out = capsys.readouterr().out
    assert "Monte Carlo" in out
    assert "victorie FC Atlas" in out
    assert "medie goluri" in out


def test_montecarlo_command_same_seed_reproducible(capsys):
    main(["montecarlo", "-n", "50", "--seed", "9"])
    out_a = capsys.readouterr().out
    main(["montecarlo", "-n", "50", "--seed", "9"])
    out_b = capsys.readouterr().out
    assert out_a == out_b


def test_montecarlo_command_respects_trials_count(capsys):
    main(["montecarlo", "-n", "37", "--seed", "1", "--top", "3"])
    out = capsys.readouterr().out
    assert "N=37" in out

    scoreline_lines = [line for line in out.splitlines() if "/ 37" in line]
    assert len(scoreline_lines) == 3


def test_match_command_tactic_change_shows_announcement(capsys):
    main([
        "match", "--home", "speranta", "--away", "fulger",
        "--away-change-minute", "60", "--away-change-mentality", "ofensiva",
        "--seed", "5",
    ])
    out = capsys.readouterr().out
    assert "schimbare la minutul 60'" in out
    assert "ofensiva" in out


def test_match_command_without_tactic_change_shows_no_announcement(capsys):
    main(["match", "--seed", "5"])
    out = capsys.readouterr().out
    assert "schimbare la minutul" not in out


def test_match_command_tactic_change_reproducible_with_seed(capsys):
    args = [
        "match", "--home", "atlas", "--away", "fulger",
        "--home-change-minute", "50", "--home-change-mentality", "defensiva",
        "--seed", "11",
    ]
    main(args)
    out_a = capsys.readouterr().out
    main(args)
    out_b = capsys.readouterr().out
    assert out_a == out_b


def test_match_command_shows_sent_off_summary_when_applicable(capsys):
    from football_sim.engine import simulate_match
    from football_sim.teams import STRONG_TEAM, WEAK_TEAM

    def has_red_card(seed):
        return any(e.red_card for e in simulate_match(STRONG_TEAM, WEAK_TEAM, seed=seed).events)

    main(["match", "--seed", str(next(seed for seed in range(100) if has_red_card(seed)))])
    out = capsys.readouterr().out
    assert "a terminat cu" in out


def test_match_command_no_sent_off_summary_when_nobody_sent_off(capsys):

    from football_sim.engine import simulate_match
    from football_sim.teams import STRONG_TEAM, WEAK_TEAM

    clean_seed = next(
        seed for seed in range(30)
        if not simulate_match(STRONG_TEAM, WEAK_TEAM, seed=seed).home_players_sent_off
        and not simulate_match(STRONG_TEAM, WEAK_TEAM, seed=seed).away_players_sent_off
    )
    main(["match", "--seed", str(clean_seed)])
    out = capsys.readouterr().out
    assert "eliminati:" not in out
