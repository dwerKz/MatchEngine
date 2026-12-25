"""Independent Poisson goals model: one attack and one defence strength per team, plus home advantage."""

import math

MAX_GOALS = 10


class PoissonModel:
    def fit(self, rows: list[dict], steps: int = 400, rate: float = 0.05, penalty: float = 1.0):
        """Gradient ascent on the likelihood, with a small pull of every strength towards average."""
        games = [(r["HomeTeam"], r["AwayTeam"], int(r["FTHG"]), int(r["FTAG"])) for r in rows]
        teams = sorted({team for game in games for team in game[:2]})
        played = {t: sum(t in game[:2] for game in games) for t in teams}
        self.attack = dict.fromkeys(teams, 0.0)
        self.defence = dict.fromkeys(teams, 0.0)
        self.base, self.home_advantage = 0.0, 0.0
        for _ in range(steps):
            attack = {t: -penalty * self.attack[t] for t in teams}
            defence = {t: -penalty * self.defence[t] for t in teams}
            base = advantage = 0.0
            for home, away, home_goals, away_goals in games:
                home_rate, away_rate = self.rates(home, away)
                home_error, away_error = home_goals - home_rate, away_goals - away_rate
                attack[home] += home_error
                defence[away] -= home_error
                attack[away] += away_error
                defence[home] -= away_error
                base += home_error + away_error
                advantage += home_error
            for t in teams:
                self.attack[t] += rate * attack[t] / played[t]
                self.defence[t] += rate * defence[t] / played[t]
            self.base += rate * base / (2 * len(games))
            self.home_advantage += rate * advantage / len(games)
        return self

    def rates(self, home: str, away: str) -> tuple[float, float]:
        """Expected goals. A team never seen in training counts as average."""
        return (
            math.exp(self.base + self.home_advantage + self.attack.get(home, 0) - self.defence.get(away, 0)),
            math.exp(self.base + self.attack.get(away, 0) - self.defence.get(home, 0)),
        )

    def predict(self, home: str, away: str) -> tuple[float, float, float]:
        """Probabilities of home win, draw and away win."""
        home_goals, away_goals = (
            [math.exp(-r) * r**k / math.factorial(k) for k in range(MAX_GOALS + 1)]
            for r in self.rates(home, away)
        )
        win = draw = loss = 0.0
        for h, p_h in enumerate(home_goals):
            for a, p_a in enumerate(away_goals):
                if h > a:
                    win += p_h * p_a
                elif h == a:
                    draw += p_h * p_a
                else:
                    loss += p_h * p_a
        total = win + draw + loss
        return win / total, draw / total, loss / total
