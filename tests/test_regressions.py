import pytest

from football_sim.cli import build_parser
from football_sim.engine import Match, run_monte_carlo
from football_sim.teams import FC_BARCELONA, REAL_MADRID


def test_substitution_does_not_leak_into_the_shared_team():
    before = list(FC_BARCELONA.players)
    match = Match(FC_BARCELONA, REAL_MADRID, seed=1)
    match.substitute("home", before[-1].name, 3)
    assert FC_BARCELONA.players == before


def test_monte_carlo_rejects_zero_trials():
    with pytest.raises(ValueError):
        run_monte_carlo(FC_BARCELONA, REAL_MADRID, n=0)


def test_cli_help_has_no_leftover_prompt_references(capsys):
    with pytest.raises(SystemExit):
        build_parser().parse_args(["match", "--help"])
    assert "Prompt" not in capsys.readouterr().out


def test_cli_rejects_zero_trials_without_a_traceback(capsys):
    with pytest.raises(SystemExit):
        build_parser().parse_args(["montecarlo", "-n", "0"])
    assert "cel putin 1" in capsys.readouterr().err
