

import random

from football_sim.engine.match_loop import MatchEvent
from football_sim.engine.probability_engine import EventType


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
    "Fault comis de {player} ({team}) asupra unei atacuri a lui {victim}.",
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
    "Nesabuinta lui {player} - al doilea galben, echipa ramane in 10.",
    "Arbitrul scoate al doilea galben pentru {player}, urmat automat de rosu.",
]

INJURY_TEMPLATES = [
    "{player} ramane la pamant, se pare ca s-a accidentat.",
    "Interventia pare sa-l fi costat pe {player} - accidentare, iese de pe teren.",
    "Ingrijorare in tabara - {player} nu poate continua, accidentat.",
    "{player} paraseste terenul accidentat, echipa ramane cu un jucator mai putin.",
]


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
        text += " " + rng.choice(INJURY_TEMPLATES).format(player=outcome.player.name)

    return f"{event.minute_label} {text}"


NOTABLE_EVENT_TYPES = {EventType.SHOT, EventType.FOUL, EventType.CORNER}


def generate_match_commentary(
    events: list[MatchEvent], notable_only: bool = True, rng: random.Random | None = None
) -> list[str]:

    rng = rng or random.Random()
    selected = [
        e for e in events
        if not notable_only or e.outcome.event_type in NOTABLE_EVENT_TYPES
        or e.yellow_card or e.red_card or e.injury
    ]
    return [generate_commentary_line(e, rng) for e in selected]
