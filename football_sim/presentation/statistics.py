

from dataclasses import dataclass

from football_sim.engine.match import MatchResult
from football_sim.engine.events import EventType


@dataclass(frozen=True)
class TeamMatchStats:
    team_name: str
    possession_pct: float
    shots: int
    shots_on_target: int
    goals: int
    corners: int
    fouls: int
    yellow_cards: int
    red_cards: int = 0
    injuries: int = 0


@dataclass(frozen=True)
class MatchStatistics:
    home: TeamMatchStats
    away: TeamMatchStats


def compute_match_statistics(result: MatchResult) -> MatchStatistics:

    home_team, away_team = result.home_team, result.away_team

    home_possession_minutes = away_possession_minutes = 0.0
    home_shots = away_shots = 0
    home_shots_on_target = away_shots_on_target = 0
    home_goals = away_goals = 0
    home_corners = away_corners = 0
    home_fouls = away_fouls = 0
    home_yellow_cards = away_yellow_cards = 0
    home_red_cards = away_red_cards = 0
    home_injuries = away_injuries = 0

    for event in result.events:
        # A foul stops play, so its duration is nobody's possession.
        if event.outcome.event_type != EventType.FOUL:
            if event.possessing_team is home_team:
                home_possession_minutes += event.duration_minutes
            else:
                away_possession_minutes += event.duration_minutes

        outcome = event.outcome
        is_home_acting = outcome.acting_team is home_team

        if outcome.shot is not None:
            if is_home_acting:
                home_shots += 1
                home_shots_on_target += outcome.shot.on_target
                home_goals += outcome.shot.goal
            else:
                away_shots += 1
                away_shots_on_target += outcome.shot.on_target
                away_goals += outcome.shot.goal

        elif outcome.event_type == EventType.CORNER:
            if is_home_acting:
                home_corners += 1
            else:
                away_corners += 1

        elif outcome.event_type == EventType.FOUL:
            if is_home_acting:
                home_fouls += 1
                home_yellow_cards += event.yellow_card
                home_red_cards += event.red_card
            else:
                away_fouls += 1
                away_yellow_cards += event.yellow_card
                away_red_cards += event.red_card


        if event.injury:
            if event.injured_team is home_team:
                home_injuries += 1
            else:
                away_injuries += 1

    total_possession = home_possession_minutes + away_possession_minutes
    home_possession_pct = 100 * home_possession_minutes / total_possession if total_possession else 50.0

    return MatchStatistics(
        home=TeamMatchStats(
            team_name=home_team.name,
            possession_pct=home_possession_pct,
            shots=home_shots,
            shots_on_target=home_shots_on_target,
            goals=home_goals,
            corners=home_corners,
            fouls=home_fouls,
            yellow_cards=home_yellow_cards,
            red_cards=home_red_cards,
            injuries=home_injuries,
        ),
        away=TeamMatchStats(
            team_name=away_team.name,
            possession_pct=100 - home_possession_pct,
            shots=away_shots,
            shots_on_target=away_shots_on_target,
            goals=away_goals,
            corners=away_corners,
            fouls=away_fouls,
            yellow_cards=away_yellow_cards,
            red_cards=away_red_cards,
            injuries=away_injuries,
        ),
    )
