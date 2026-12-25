"""Simulated per match averages have to stay close to real matches (see analysis/real_data.py)."""

import pytest

from analysis.real_data import averages
from football_sim.scripts.calibrate import measure

# allowed distance from the real value
TOLERANCES = {
    "goals": 0.25,
    "shots": 2.0,
    "shots_on_target": 0.9,
    "fouls": 2.0,
    "corners": 1.0,
    "yellow_cards": 0.5,
    "red_cards": 0.1,
    "home_wins": 0.04,
    "draws": 0.035,
}


@pytest.fixture(scope="module")
def simulated():
    return measure(1000)


@pytest.fixture(scope="module")
def real():
    return averages()


@pytest.mark.parametrize("name", TOLERANCES)
def test_match_average_is_close_to_real_football(simulated, real, name):
    assert simulated[name] == pytest.approx(real[name], abs=TOLERANCES[name])
