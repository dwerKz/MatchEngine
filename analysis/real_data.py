"""Real match statistics for five European leagues.

Source: football-data.co.uk, via github.com/datasets/football-datasets (public domain, PDDL 1.0).
Refresh the CSV files with: python3 -m analysis.real_data
"""

import csv
import io
import urllib.request
from pathlib import Path

DATA_DIR = Path(__file__).parent / "data"
BASE_URL = "https://raw.githubusercontent.com/datasets/football-datasets/main/datasets"
LEAGUES = ("premier-league", "la-liga", "serie-a", "bundesliga", "ligue-1")
SEASONS = ("2324", "2425", "2526")
COLUMNS = (
    "Date", "HomeTeam", "AwayTeam", "FTHG", "FTAG", "FTR",
    "HS", "AS", "HST", "AST", "HF", "AF", "HC", "AC", "HY", "AY", "HR", "AR",
)
# name used by the simulator -> (home column, away column)
STATS = {
    "goals": ("FTHG", "FTAG"),
    "shots": ("HS", "AS"),
    "shots_on_target": ("HST", "AST"),
    "fouls": ("HF", "AF"),
    "corners": ("HC", "AC"),
    "yellow_cards": ("HY", "AY"),
    "red_cards": ("HR", "AR"),
}


def load(league: str, season: str) -> list[dict]:
    with open(DATA_DIR / f"{league}-{season}.csv", newline="", encoding="utf-8") as handle:
        return list(csv.DictReader(handle))


def load_all(seasons=SEASONS) -> list[dict]:
    return [row for league in LEAGUES for season in seasons for row in load(league, season)]


def averages(rows: list[dict] | None = None) -> dict:
    """Per match averages (both teams together) and home/draw shares."""
    rows = load_all() if rows is None else rows
    result = {}
    for name, (home, away) in STATS.items():
        values = [int(r[home]) + int(r[away]) for r in rows if r[home] and r[away]]
        result[name] = sum(values) / len(values)
    result["home_wins"] = sum(r["FTR"] == "H" for r in rows) / len(rows)
    result["draws"] = sum(r["FTR"] == "D" for r in rows) / len(rows)
    return result


def fetch() -> None:
    DATA_DIR.mkdir(exist_ok=True)
    for league in LEAGUES:
        for season in SEASONS:
            url = f"{BASE_URL}/{league}/season-{season}.csv"
            with urllib.request.urlopen(url, timeout=30) as response:
                rows = csv.DictReader(io.StringIO(response.read().decode("utf-8-sig")))
                with open(DATA_DIR / f"{league}-{season}.csv", "w", newline="", encoding="utf-8") as handle:
                    writer = csv.DictWriter(handle, COLUMNS, extrasaction="ignore", lineterminator="\n")
                    writer.writeheader()
                    writer.writerows(rows)
            print(league, season)


if __name__ == "__main__":
    fetch()
