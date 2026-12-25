

import random

from football_sim.engine.match import MatchEvent
from football_sim.engine.events import EventType


GOAL_TEMPLATES = [
    "GOOOL! {player} marcheaza pentru {team}!",
    "{player} inscrie! {team} isi vede eforturile rasplatite.",
    "Este gol! {player} nu a ratat ocazia pentru {team}.",
    "Fantastic! {player} trimite mingea in plasa pentru {team}!",
]

SHOT_SAVED_TEMPLATES = [
    "{player} suteaza, dar {goalkeeper} respinge sigur.",
    "Ocazie mare pentru {team} - {goalkeeper} scoate mingea de la vinclu!",
    "{player} incearca, {goalkeeper} este la post si apara.",
    "Sut periculos de la {player}, {goalkeeper} intervine impecabil.",
]

SHOT_OFF_TARGET_TEMPLATES = [
    "{player} suteaza, dar mingea trece pe langa poarta.",
    "Ocazie ratata de {team} - {player} nu reuseste sa incadreze poarta.",
    "{player} trage, insa fara precizie.",
    "Sansa irosita pentru {team}, sutul lui {player} iese afara.",
]

FOUL_TEMPLATES = [
    "Fault comis de {player} ({team}) in timp ce {victim} ataca.",
    "{player} intervine dur, iar arbitrul fluiera fault in favoarea lui {victim}.",
    "{team} comite fault, {victim} va relua jocul cu o lovitura libera.",
    "Interventie nereglementara a lui {player}, fault pentru {victim}.",
]

CORNER_TEMPLATES = [
    "{team} castiga un corner.",
    "Minge la corner pentru {team}.",
    "{team} va executa o lovitura de colt.",
    "Corner pentru {team} dupa o faza de presiune.",
]

ADVANCE_TEMPLATES = [
    "{team} avanseaza cu mingea.",
    "Constructie atenta din partea lui {team}.",
    "{team} progreseaza spre poarta adversa.",
    "Faza de posesie pentru {team}, echipa avanseaza.",
]

POSSESSION_CHANGE_TEMPLATES = [
    "{player} recupereaza mingea pentru {team}.",
    "Interventie reusita a lui {player} - {team} preia initiativa.",
    "{team} castiga mingea inapoi, {player} intervine decisiv.",
    "Recuperare importanta din partea lui {player} pentru {team}.",
]

YELLOW_CARD_TEMPLATES = [
    "Arbitrul scoate cartonasul galben pentru {player}.",
    "{player} este avertizat cu cartonas galben.",
    "Cartonas galben pentru {player} - interventia a fost prea dura.",
    "Galben in carnetul arbitrului pentru {player}.",
]

RED_CARD_TEMPLATES = [
    "Cartonas rosu direct pentru {player}! Interventie extrem de dura.",
    "Arbitrul nu ezita - rosu pentru {player}!",
    "{player} este eliminat! Fault grav, fara drept de apel.",
    "Rosu direct! {player} paraseste terenul mai devreme.",
]

SECOND_YELLOW_RED_TEMPLATES = [
    "Al doilea cartonas galben pentru {player} - inseamna rosu!",
    "{player} vede al 2-lea galben si e eliminat.",
    "Nesabuinta lui {player} - al doilea galben, echipa ramane cu un om mai putin.",
    "Arbitrul scoate al doilea galben pentru {player}, urmat automat de rosu.",
]

INJURY_TEMPLATES = [
    "{player} ramane la pamant, se pare ca s-a accidentat.",
    "Interventia pare sa-l fi costat pe {player} - accidentare, iese de pe teren.",
    "Ingrijorare in tabara - {player} nu poate continua, accidentat.",
    "{player} paraseste terenul accidentat.",
]


PENALTY_AWARDED_TEMPLATES = [
    "Penalty pentru {team}!",
    "Arbitrul arata punctul cu var: penalty pentru {team}.",
    "Fault in careu - {team} primeste penalty.",
    "Lovitura de la 11 metri pentru {team}!",
]

PENALTY_GOAL_TEMPLATES = [
    "{player} transforma penalty-ul pentru {team}!",
    "GOOOL din penalty! {player} nu il iarta pe {goalkeeper}.",
    "{player} executa perfect - gol pentru {team}.",
    "Penalty transformat de {player}.",
]

PENALTY_MISSED_TEMPLATES = [
    "{player} rateaza penalty-ul!",
    "{goalkeeper} apara penalty-ul lui {player}!",
    "Ocazie uriasa pierduta: {player} nu inscrie de la 11 metri.",
    "Penalty ratat de {player}.",
]


def _penalty_templates(event: MatchEvent) -> list[str]:
    shot = event.outcome.shot
    if shot.goal:
        return PENALTY_GOAL_TEMPLATES
    # "apara" needs the keeper to have saved it
    return PENALTY_MISSED_TEMPLATES if shot.on_target else [PENALTY_MISSED_TEMPLATES[0], PENALTY_MISSED_TEMPLATES[3]]


def _shot_templates(event: MatchEvent) -> list[str]:
    shot = event.outcome.shot
    assert shot is not None
    if shot.goal:
        return GOAL_TEMPLATES
    if shot.on_target:
        return SHOT_SAVED_TEMPLATES
    return SHOT_OFF_TARGET_TEMPLATES


_TEMPLATES_BY_EVENT_TYPE = {
    EventType.FOUL: lambda _event: FOUL_TEMPLATES,
    EventType.CORNER: lambda _event: CORNER_TEMPLATES,
    EventType.ADVANCE: lambda _event: ADVANCE_TEMPLATES,
    EventType.POSSESSION_CHANGE: lambda _event: POSSESSION_CHANGE_TEMPLATES,
    EventType.SHOT: _shot_templates,
    EventType.PENALTY: _penalty_templates,
}


def generate_commentary_line(event: MatchEvent, rng: random.Random | None = None) -> str:

    rng = rng or random.Random()
    outcome = event.outcome

    templates = _TEMPLATES_BY_EVENT_TYPE[outcome.event_type](event)
    text = rng.choice(templates).format(
        team=outcome.acting_team.name,
        player=outcome.player.name if outcome.player else "",
        goalkeeper=outcome.shot.goalkeeper.name if outcome.shot else "",


        victim=outcome.next_possession_team.name if outcome.event_type == EventType.FOUL else "",
    )

    if event.red_card:
        template_set = SECOND_YELLOW_RED_TEMPLATES if event.second_yellow else RED_CARD_TEMPLATES
        text += " " + rng.choice(template_set).format(player=outcome.player.name)
    elif event.yellow_card:
        text += " " + rng.choice(YELLOW_CARD_TEMPLATES).format(player=outcome.player.name)

    if event.injury:
        text += " " + rng.choice(INJURY_TEMPLATES).format(player=event.injured_player)

    if event.penalty_awarded:
        text += " " + rng.choice(PENALTY_AWARDED_TEMPLATES).format(team=event.possessing_team.name)

    for side, out_name, in_name in event.substitutions:
        text += f" Schimbare ({'gazde' if side == 'home' else 'oaspeti'}): {out_name} iese, {in_name} intra."

    return f"{event.minute_label} {text}"


NOTABLE_EVENT_TYPES = {EventType.SHOT, EventType.PENALTY, EventType.FOUL, EventType.CORNER}


def generate_match_commentary(
    events: list[MatchEvent], notable_only: bool = True, rng: random.Random | None = None
) -> list[str]:

    rng = rng or random.Random()
    selected = [
        e for e in events
        if not notable_only or e.outcome.event_type in NOTABLE_EVENT_TYPES
        or e.yellow_card or e.red_card or e.injury or e.substitutions
    ]
    return [generate_commentary_line(e, rng) for e in selected]
