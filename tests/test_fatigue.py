

import pytest

from football_sim.engine import (
    FATIGUE_FULL_MATCH_MINUTES,
    MAX_PENALTY_HIGH_STAMINA,
    MAX_PENALTY_LOW_STAMINA,
    apply_fatigue,
    compute_team_ratings,
    fatigue_penalty,
    simulate_match,
)
from football_sim.fixtures import STRONG_TEAM, WEAK_TEAM, mirror_team


def test_no_fatigue_at_kickoff():
    for stamina in (1, 10, 20):
        assert fatigue_penalty(stamina, elapsed_minutes=0.0) == 0.0


def test_low_stamina_player_penalized_more_than_high_stamina_at_full_time():
    low = fatigue_penalty(stamina=1, elapsed_minutes=FATIGUE_FULL_MATCH_MINUTES)
    high = fatigue_penalty(stamina=20, elapsed_minutes=FATIGUE_FULL_MATCH_MINUTES)
    assert low == pytest.approx(MAX_PENALTY_LOW_STAMINA)
    assert high == pytest.approx(MAX_PENALTY_HIGH_STAMINA)
    assert low > high


def test_fatigue_penalty_capped_beyond_90_minutes():
    at_90 = fatigue_penalty(stamina=8, elapsed_minutes=90.0)
    at_120 = fatigue_penalty(stamina=8, elapsed_minutes=120.0)
    assert at_90 == pytest.approx(at_120)


def test_fatigue_penalty_increases_monotonically_with_time():
    values = [fatigue_penalty(stamina=10, elapsed_minutes=m) for m in (0, 20, 40, 60, 80, 90)]
    assert values == sorted(values)


def test_apply_fatigue_only_changes_speed_and_stamina():
    fatigued = apply_fatigue(STRONG_TEAM, elapsed_minutes=90.0)
    for original, tired in zip(STRONG_TEAM.players, fatigued.players):
        assert tired.attributes.speed <= original.attributes.speed
        assert tired.attributes.stamina <= original.attributes.stamina

        for attr in ("passing", "positioning", "strength", "vision"):
            assert getattr(tired.attributes, attr) == getattr(original.attributes, attr)


def test_apply_fatigue_never_drops_below_one():
    fatigued = apply_fatigue(WEAK_TEAM, elapsed_minutes=200.0)
    for player in fatigued.players:
        assert player.attributes.speed >= 1
        assert player.attributes.stamina >= 1


def test_apply_fatigue_at_zero_minutes_is_noop():
    fatigued = apply_fatigue(STRONG_TEAM, elapsed_minutes=0.0)
    assert fatigued is STRONG_TEAM


def test_apply_fatigue_produces_a_still_valid_team():


    fatigued = apply_fatigue(STRONG_TEAM, elapsed_minutes=90.0)
    assert len(fatigued.players) == 11
    assert fatigued.formation == STRONG_TEAM.formation


def test_fatigue_lowers_attack_midfield_defense_but_not_possession():
    fresh = compute_team_ratings(STRONG_TEAM, fatigue_minutes=0.0)
    tired = compute_team_ratings(STRONG_TEAM, fatigue_minutes=90.0)

    assert tired.attack < fresh.attack
    assert tired.midfield < fresh.midfield
    assert tired.defense < fresh.defense

    assert tired.possession == pytest.approx(fresh.possession)


def test_fatigue_ratings_stay_within_bounds():
    ratings = compute_team_ratings(WEAK_TEAM, fatigue_minutes=90.0)
    for value in (ratings.attack, ratings.midfield, ratings.defense, ratings.possession):
        assert 0 <= value <= 100


def test_ratings_visible_in_debug_decline_over_the_match():
    result = simulate_match(STRONG_TEAM, WEAK_TEAM, seed=1)

    def _weak_team_attack(event):
        debug = event.outcome.debug
        if debug.possession_team_name == WEAK_TEAM.name:
            return debug.possession_ratings.attack
        if debug.other_team_name == WEAK_TEAM.name:
            return debug.other_ratings.attack
        return None

    early_events = [e for e in result.events if e.half == 1 and e.minute_in_half < 5]
    late_events = [e for e in result.events if e.half == 2 and e.minute_in_half > 40]
    assert early_events and late_events


    early_attack = next(v for e in early_events if (v := _weak_team_attack(e)) is not None)
    late_attack = next(v for e in late_events if (v := _weak_team_attack(e)) is not None)
    assert late_attack < early_attack


def test_same_seed_still_reproducible_with_fatigue():


    result_a = simulate_match(STRONG_TEAM, WEAK_TEAM, seed=55)
    result_b = simulate_match(STRONG_TEAM, WEAK_TEAM, seed=55)
    assert result_a.home_score == result_b.home_score
    assert result_a.away_score == result_b.away_score
    assert len(result_a.events) == len(result_b.events)


def test_low_stamina_team_fades_more_than_high_stamina_team():


    import dataclasses

    from football_sim.models import OutfieldAttributes, Player

    def _team_with_stamina(stamina: int, name: str):
        players = []
        for p in STRONG_TEAM.players:
            if p.position.value == "GK":
                players.append(p)
                continue
            new_attrs = dataclasses.replace(p.attributes, stamina=stamina)
            players.append(dataclasses.replace(p, attributes=new_attrs))
        return dataclasses.replace(STRONG_TEAM, name=name, players=players)

    low_stamina_team = _team_with_stamina(2, "Rezistenta mica")
    high_stamina_team = _team_with_stamina(19, "Rezistenta mare")

    fresh_low = compute_team_ratings(low_stamina_team, fatigue_minutes=0.0)
    tired_low = compute_team_ratings(low_stamina_team, fatigue_minutes=90.0)
    fresh_high = compute_team_ratings(high_stamina_team, fatigue_minutes=0.0)
    tired_high = compute_team_ratings(high_stamina_team, fatigue_minutes=90.0)

    drop_low = fresh_low.attack - tired_low.attack
    drop_high = fresh_high.attack - tired_high.attack
    assert drop_low > drop_high
