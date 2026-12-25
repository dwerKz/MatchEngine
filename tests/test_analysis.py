import pytest

from analysis.evaluate import score
from analysis.poisson import PoissonModel
from analysis.real_data import load


def test_real_data_is_complete():
    assert len(load("premier-league", "2526")) == 380


@pytest.fixture(scope="module")
def model():
    return PoissonModel().fit(load("premier-league", "2324") + load("premier-league", "2425"))


def test_poisson_prefers_the_stronger_side_and_the_home_side(model):
    home_win, draw, away_win = model.predict("Man City", "Luton")
    assert home_win > 0.7 > away_win
    assert home_win + draw + away_win == pytest.approx(1.0)
    assert model.home_advantage > 0


def test_poisson_matches_the_average_goals_it_was_trained_on(model):
    rows = load("premier-league", "2425")
    predicted = sum(sum(model.rates(r["HomeTeam"], r["AwayTeam"])) for r in rows) / len(rows)
    assert predicted == pytest.approx(3.0, abs=0.25)


def test_scores_reward_confident_correct_predictions():
    good, bad = score([(0.8, 0.1, 0.1)], ["H"]), score([(0.8, 0.1, 0.1)], ["A"])
    assert good["log_loss"] < bad["log_loss"] and good["brier"] < bad["brier"]
