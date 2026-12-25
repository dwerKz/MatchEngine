# Football Match Simulation Engine

A probability based football match simulator, similar in spirit to the match engine in Football Manager. Give it two teams with player attributes, a formation, and tactics, and it simulates a full match: goals, shots, fouls, cards, injuries, and a live text commentary, all driven by the actual skill gap between the two sides rather than a coin flip. It comes with a command line interface for running matches and large batches of simulations, plus a web interface with an animated pitch where you can watch a match play out and make substitutions while it's running.

![tests](https://github.com/dwerKz/MatchEngine/actions/workflows/tests.yml/badge.svg)

**[Live demo](https://dwerkz.github.io/MatchEngine/)**: the Python engine runs in your browser, nothing to install.

![A match playing on the pitch view](docs/match.gif)

## Stack

**Engine:** Python, standard library only

**Testing:** pytest

**Web interface:** plain HTML, CSS, and JavaScript, no framework; the hosted demo uses Pyodide

The web interface is not a separate reimplementation of the engine. It runs the same Python code as the command line tool, one event at a time, through a small local server or, in the hosted demo, directly in the browser, so a substitution made in the browser affects the actual simulation as it runs. Commentary and statistics come from Python too.

## Project layout

```
football_sim/
  models/           player, team, formation, tactics and pitch data structures
  engine/
    match.py        the one match loop (CLI, Monte Carlo, seasons and web all use it)
    events.py       what happens next: event probabilities, shots and penalties
    ratings.py      team ratings from attributes, tactics, fatigue and missing players
    discipline.py   cards and injuries
    fatigue.py      stamina and minutes played
    bench.py        generated reserves
    season.py       double round robin seasons and title odds
    monte_carlo.py  many matches, aggregated
    config.py       all the tuning numbers
  presentation/     commentary, match statistics, debug output
  data/teams.json   squads, tactics and club colors
  teams.py          loads the registry
  scripts/          reports, calibration search, tactic balance check
  cli.py            command line interface
analysis/           real match data, Poisson baseline and evaluation
web/
  api.py            the JSON API, with or without HTTP
  server.py         local web server
  static/           the pitch view
  demo/, build_demo.py   the hosted demo
tests/              pytest suite
```

## Running it locally

### Setup

```bash
pip install -r requirements.txt
pytest
```

Python 3.10 or newer. No dependencies beyond pytest itself. The web server runs on the standard library, nothing extra to install for it.

### Command line

```bash
python3 -m football_sim.cli teams
python3 -m football_sim.cli match --home atlas --away fulger --seed 7
python3 -m football_sim.cli montecarlo --home atlas --away speranta -n 1000
python3 -m football_sim.cli season --seed 1     # one 20 club season: the final table
python3 -m football_sim.cli season -n 500       # title and top four odds, uses all CPU cores
```

`--seed` makes a match reproducible, useful if you want to replay the exact same game. Add `--debug` to see the ratings and probabilities that went into a specific event, or `--live` to have the commentary print with a short delay between lines instead of dumping the whole match at once.

### Web interface

```bash
python3 -m web.server
```

Then open `http://localhost:8420`. Pick a home and away team, start the match, and watch it play out on the pitch. You can pause, change the playback speed, and substitute a player from the bench mid match (up to 5 per team). Playback pauses when someone gets injured so you can replace them.

## How it actually works

Each team gets four ratings, attack, midfield, defense, and possession, computed from a weighted combination of the relevant player attributes for that zone, then adjusted for formation and tactics. A high pressing, offensive team trades some defensive solidity for a stronger attack, for example.

When two teams face off, the gap between their ratings goes through a sigmoid curve to produce a probability, rather than a straight linear difference. That keeps a small talent gap from mattering too much and a huge one from producing guaranteed outcomes. Home advantage and a bit of per match randomness are added on top, so the same two teams don't play the exact same game twice.

A match is simulated as a chain of events: a team in possession can advance the ball, lose it, win a corner, commit a foul, or take a shot, depending on the zone of the pitch and the ratings on both sides. Each event changes the zone and possession for the next one, and that chain is what drives the match forward until full time.

Fatigue grows with the minutes each player has actually been on the pitch, hits speed and stamina hardest, and hurts players with low stamina more. Simulated managers use that: they replace tired players after the hour and keep changes back for injuries. Shots that follow a corner are headers, so defenders score too. A foul in the attacking third can give a penalty. Fouls can produce a yellow or a straight red, and a second yellow is an automatic red. A side with fewer men scores about a third less and concedes about a quarter more, close to what Vecer, Kopriva and Ichiba measured (2009). An injured player, either the one tackling or the one tackled, can be replaced: automatically in simulated matches, by hand in the web view.

Every tactic is a trade-off. An offensive mentality opens the game up at both ends, which helps the better side, while a weaker side does better sitting back. High pressing wins more of the ball but tires players faster. Wide play gets more corners and gives up midfield. `python3 -m football_sim.scripts.balance_tactics` checks that no option is simply better than the neutral one. Tactics can be changed mid match from the command line (`--home-change-minute 60 --home-change-mentality defensiva`); the web view does not expose tactic changes.

## Compared with real football

Real figures are from 5,256 matches in five leagues, 2023-24 to 2025-26 ([football-data.co.uk](https://www.football-data.co.uk) via [datasets/football-datasets](https://github.com/datasets/football-datasets), public domain). Simulated figures come from 5,000 matches. Per match, both teams together:

| | Simulated | Real |
|---|---|---|
| Goals | 2.84 | 2.83 |
| Shots | 24.7 | 25.3 |
| Shots on target | 8.7 | 8.8 |
| Fouls | 23.4 | 23.6 |
| Corners | 10.0 | 9.7 |
| Yellow cards | 3.97 | 4.06 |
| Red cards | 0.21 | 0.19 |
| Home wins | 42.7% | 43.0% |
| Draws | 24.8% | 25.6% |

`tests/test_calibration.py` keeps these close, and `python3 -m football_sim.scripts.calibrate` searches for better values.

### Predicting 2025-26

`python3 -m analysis.evaluate` fits a Poisson goals model on 2023-24 and 2024-25 and scores it on the following season. Lower is better for log loss and Brier score.

| 72 matches between clubs the engine has | Log loss | Brier | Accuracy |
|---|---|---|---|
| Home/draw/away frequencies | 1.049 | 0.633 | 48.6% |
| Poisson model | 1.069 | 0.642 | 47.2% |
| This engine | 1.029 | 0.618 | 52.8% |

On all 1,752 matches the Poisson model beats the frequencies clearly (log loss 1.009 against 1.073). The engine's lead on the 72 is **not evidence that it is better**: the difference from Poisson is 0.040 with a standard error of 0.032, and its squads are hand written with knowledge of the players' current reputations, which the Poisson model did not have.

## Teams

There are 23 teams to choose from: three fictional ones used for testing (a strong, a mid table, and a weak side), and 20 real European clubs across the top leagues, each with their own formation and tactical setup.

## A few things worth knowing

Player attributes for the real clubs are made up for the simulation. They are not scouting ratings from any real source, just numbers picked to be roughly in line with each player's reputation and position.

Club rosters are a snapshot, not something that stays in sync with actual transfers. A player might have moved on by the time you're reading this.

Substitutes are generic reserve players, not real ones. Researching a realistic bench for 23 clubs wasn't practical, so each team gets a handful of invented reserves instead, one of them a goalkeeper. Goalkeepers can only be substituted for goalkeepers.

Player movement on the pitch in the web interface is an approximation based on which third of the field the ball is in, not an actual physics simulation of players running around. It gives a sense of where the play is happening without pretending to be a full match engine like the games it's inspired by.
