

import dataclasses

from football_sim.models import Team

FATIGUE_FULL_MATCH_MINUTES = 90.0


MAX_PENALTY_LOW_STAMINA = 5.0
MAX_PENALTY_HIGH_STAMINA = 1.0


def _max_penalty_for_stamina(stamina: int) -> float:

    fraction = (stamina - 1) / 19
    return MAX_PENALTY_LOW_STAMINA - (MAX_PENALTY_LOW_STAMINA - MAX_PENALTY_HIGH_STAMINA) * fraction


def fatigue_penalty(stamina: int, elapsed_minutes: float) -> float:

    progress = min(1.0, max(0.0, elapsed_minutes / FATIGUE_FULL_MATCH_MINUTES))
    return progress * _max_penalty_for_stamina(stamina)


def apply_fatigue(team: Team, elapsed_minutes: float) -> Team:

    if elapsed_minutes <= 0:
        return team

    new_players = []
    for player in team.players:
        penalty = fatigue_penalty(player.attributes.stamina, elapsed_minutes)
        if penalty <= 0:
            new_players.append(player)
            continue
        new_speed = max(1, round(player.attributes.speed - penalty))
        new_stamina = max(1, round(player.attributes.stamina - penalty))
        new_attributes = dataclasses.replace(player.attributes, speed=new_speed, stamina=new_stamina)
        new_players.append(dataclasses.replace(player, attributes=new_attributes))

    return dataclasses.replace(team, players=new_players)
