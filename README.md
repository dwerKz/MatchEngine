# Football Match Simulation Engine

A probability based football match simulator, similar in spirit to the match engine in Football Manager. Give it two teams with player attributes, a formation, and tactics, and it simulates a full match: goals, shots, fouls, cards, injuries, and a live text commentary, all driven by the actual skill gap between the two sides rather than a coin flip. It comes with a command line interface for running matches and large batches of simulations, plus a web interface with an animated pitch where you can watch a match play out and make substitutions while it's running.

## Stack

**Engine:** Python, standard library only

**Testing:** pytest

**Web interface:** plain HTML, CSS, and JavaScript, no framework or build step

The web interface is not a separate reimplementation of the engine. It talks to a small local server that runs the same Python code used by the command line tool, one event at a time, so anything you do in the browser (a substitution, a tactical change) affects the actual simulation as it runs.

## Project layout

```
football_sim/
  models/         player, team, formation and tactics data structures
  engine/         ratings, the probability engine, the match loop, fatigue, cards, monte carlo
  presentation/   commentary generation, match statistics, debug output
  fixtures/       sample teams and real club rosters
  scripts/        standalone reports (event distributions, monte carlo results)
  cli.py          command line interface

webapp/
  index.html      the pitch view, connected live to the engine

webserver.py      local server exposing the engine over a small JSON API
tests/            pytest suite covering the engine, the CLI, and the web layer
```

## Running it locally

### Setup

```bash
pip install -r requirements.txt
pytest
```

No dependencies beyond pytest itself. The web server runs on the standard library, nothing extra to install for it.

### Command line

```bash
python3 -m football_sim.cli teams
python3 -m football_sim.cli match --home atlas --away fulger --seed 7
python3 -m football_sim.cli montecarlo --home atlas --away speranta -n 1000
```

`--seed` makes a match reproducible, useful if you want to replay the exact same game. Add `--debug` to see the ratings and probabilities that went into a specific event, or `--live` to have the commentary print with a short delay between lines instead of dumping the whole match at once.

### Web interface

```bash
python3 webserver.py
```

Then open `http://localhost:8420`. Pick a home and away team, start the match, and watch it play out on the pitch. You can pause, change the playback speed, and substitute a player from the bench mid match.

## How it actually works

Each team gets four ratings, attack, midfield, defense, and possession, computed from a weighted combination of the relevant player attributes for that zone, then adjusted for formation and tactics. A high pressing, offensive team trades some defensive solidity for a stronger attack, for example.

When two teams face off, the gap between their ratings goes through a sigmoid curve to produce a probability, rather than a straight linear difference. That keeps a small talent gap from mattering too much and a huge one from producing guaranteed outcomes. Home advantage and a bit of per match randomness are added on top, so the same two teams don't play the exact same game twice.

A match is simulated as a chain of events: a team in possession can advance the ball, lose it, win a corner, commit a foul, or take a shot, depending on the zone of the pitch and the ratings on both sides. Each event changes the zone and possession for the next one, and that chain is what drives the match forward until full time.

Fatigue lowers speed and stamina as the match goes on, more so for players with low stamina to begin with. Tactics can be changed mid match and take effect immediately. Fouls can produce a yellow or a straight red depending on how the team is set up, a second yellow is an automatic red, and both red cards and injuries take a player off the pitch for the rest of the match, with the team's ratings recalculated to reflect playing a man down.

There is also a Monte Carlo mode that runs the same matchup hundreds or thousands of times and aggregates the results into a score distribution and win or draw percentages, which is how the underlying probabilities were tuned to look like realistic football rather than random noise.

## Teams

There are 23 teams to choose from: three fictional ones used for testing (a strong, a mid table, and a weak side), and 20 real European clubs across the top leagues, each with their own formation and tactical setup.

## A few things worth knowing

Player attributes for the real clubs are made up for the simulation. They are not scouting ratings from any real source, just numbers picked to be roughly in line with each player's reputation and position.

Club rosters are a snapshot, not something that stays in sync with actual transfers. A player might have moved on by the time you're reading this.

Substitutes are generic reserve players, not real ones. Researching a realistic bench for 23 clubs wasn't practical, so each team gets a handful of invented reserves instead, one of them a goalkeeper. Goalkeepers can only be substituted for goalkeepers.

Player movement on the pitch in the web interface is an approximation based on which third of the field the ball is in, not an actual physics simulation of players running around. It gives a sense of where the play is happening without pretending to be a full match engine like the games it's inspired by.
