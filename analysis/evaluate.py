"""How well do the models predict the 2025-26 season?

Run with: python3 -m analysis.evaluate
The Poisson model and the frequency baseline are fitted on 2023-24 and 2024-25 only. The engine
uses its hand written squads, so it can only be scored where both clubs are in data/teams.json.
"""

import math

from analysis.poisson import PoissonModel
from analysis.real_data import LEAGUES, load
from football_sim.engine import run_monte_carlo
from football_sim.teams import TEAMS

TRAIN_SEASONS, TEST_SEASON = ("2324", "2425"), "2526"
OUTCOMES = "HDA"
# name in the data -> key in data/teams.json
ENGINE_KEYS = {
    "Arsenal": "arsenal", "Chelsea": "chelsea", "Liverpool": "liverpool", "Man City": "city",
    "Man United": "united", "Newcastle": "newcastle", "Tottenham": "tottenham",
    "Barcelona": "barcelona", "Real Madrid": "real", "Ath Madrid": "atletico",
    "Inter": "inter", "Milan": "milan", "Juventus": "juventus", "Napoli": "napoli",
    "Bayern Munich": "bayern", "Dortmund": "dortmund", "Leverkusen": "leverkusen",
    "RB Leipzig": "leipzig", "Paris SG": "psg",
}


def score(predictions: list[tuple], results: list[str]) -> dict:
    """Log loss and Brier score (lower is better) and how often the favourite won."""
    log_loss = brier = correct = 0.0
    for probabilities, result in zip(predictions, results):
        actual = OUTCOMES.index(result)
        log_loss -= math.log(max(1e-9, probabilities[actual]))
        brier += sum((p - (i == actual)) ** 2 for i, p in enumerate(probabilities))
        correct += max(range(3), key=probabilities.__getitem__) == actual
    n = len(results)
    return {"matches": n, "log_loss": log_loss / n, "brier": brier / n, "accuracy": correct / n}


def paired_difference(first: list[tuple], second: list[tuple], results: list[str]) -> tuple[float, float]:
    """Mean log loss of `first` minus `second` on the same matches, with its standard error."""
    differences = [
        math.log(max(1e-9, b[OUTCOMES.index(r)])) - math.log(max(1e-9, a[OUTCOMES.index(r)]))
        for a, b, r in zip(first, second, results)
    ]
    n = len(differences)
    mean = sum(differences) / n
    variance = sum((d - mean) ** 2 for d in differences) / (n - 1)
    return mean, math.sqrt(variance / n)


def engine_prediction(home: str, away: str, trials: int = 600) -> tuple:
    result = run_monte_carlo(TEAMS[ENGINE_KEYS[home]], TEAMS[ENGINE_KEYS[away]], n=trials, seed=1)
    counts = [result.home_win_pct, result.draw_pct, result.away_win_pct]
    smoothed = [c * trials / 100 + 0.5 for c in counts]  # never exactly zero
    return tuple(c / sum(smoothed) for c in smoothed)


def evaluate(trials: int = 600) -> dict:
    predictions = {"all": {"frequencies": [], "poisson": []}, "shared": {"frequencies": [], "poisson": [], "engine": []}}
    results = {"all": [], "shared": []}
    for league in LEAGUES:
        train = [row for season in TRAIN_SEASONS for row in load(league, season)]
        model = PoissonModel().fit(train)
        frequencies = tuple(sum(r["FTR"] == o for r in train) / len(train) for o in OUTCOMES)
        for row in load(league, TEST_SEASON):
            home, away = row["HomeTeam"], row["AwayTeam"]
            groups = ["all"] + (["shared"] if home in ENGINE_KEYS and away in ENGINE_KEYS else [])
            for group in groups:
                predictions[group]["frequencies"].append(frequencies)
                predictions[group]["poisson"].append(model.predict(home, away))
                results[group].append(row["FTR"])
            if "shared" in groups:
                predictions["shared"]["engine"].append(engine_prediction(home, away, trials))
    scores = {
        group: {name: score(p, results[group]) for name, p in models.items()}
        for group, models in predictions.items()
    }
    shared = predictions["shared"]
    difference = paired_difference(shared["engine"], shared["poisson"], results["shared"])
    return scores | {"engine_minus_poisson": difference}


def main() -> None:
    scores = evaluate()
    difference, error = scores.pop("engine_minus_poisson")
    for group, models in scores.items():
        print("All matches of 2025-26" if group == "all" else "Matches between clubs the engine has")
        for name, m in models.items():
            print(
                f"  {name:12} matches {m['matches']:5}  log loss {m['log_loss']:.3f}  "
                f"Brier {m['brier']:.3f}  accuracy {m['accuracy']:.1%}"
            )

    print(f"engine minus poisson log loss: {difference:+.3f} +/- {error:.3f} (one standard error)")


if __name__ == "__main__":
    main()
