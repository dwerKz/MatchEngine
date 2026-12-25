"""Tunable numbers.

tests/test_calibration.py compares what they add up to with real matches (analysis/real_data.py);
football_sim/scripts/calibrate.py searches for better values.
"""

from football_sim.models import DefensiveLine, Mentality, Pressing, Tempo, Width
from football_sim.models.pitch import EventType, Zone

# Match rules
REGULATION_HALF_MINUTES = 45.0
MAX_SUBSTITUTIONS = 5

# Match clock
EVENT_DURATION_RANGES = {
    EventType.ADVANCE: (0.24, 0.96),
    EventType.POSSESSION_CHANGE: (0.16, 0.80),
    EventType.FOUL: (0.80, 2.00),
    EventType.CORNER: (0.40, 1.20),
    EventType.SHOT: (0.40, 1.20),
    EventType.PENALTY: (0.80, 1.80),
}
GOAL_CELEBRATION_RANGE = (1.0, 2.0)
STOPPAGE_BASE_MINUTES = 1.0
STOPPAGE_PER_FOUL = 0.15
STOPPAGE_PER_POSSESSION_CHANGE = 0.03
STOPPAGE_MAX_MINUTES = 8

# Ratings and fatigue
# Only a safety net: elite sides go past 100 once tactics and home advantage are added.
RATING_CEILING = 150.0
SIGMOID_STEEPNESS = 0.05
HOME_ADVANTAGE_BONUS = 8.5
MATCH_NOISE_STD_DEV = 2.5
FATIGUE_FULL_MATCH_MINUTES = 90.0
MAX_PENALTY_LOW_STAMINA = 5.0  # attribute points lost at full time
MAX_PENALTY_HIGH_STAMINA = 1.0
FATIGUE_TECHNICAL_FACTOR = 0.5
FATIGUE_REFRESH_MINUTES = 5
TEAM_PENALTY_PER_MISSING = 4.0
ZONE_PENALTY_PER_MISSING = 6.0

# What happens next
DEFENSE_PROGRESS_RANGE = (0.45, 0.85)
MIDFIELD_PROGRESS_RANGE = (0.35, 0.75)
MIDFIELD_LONG_SHOT_PROBABILITY = 0.034
ATTACK_SHOT_RANGE = (0.233, 0.539)
FOUL_SHARE_OF_REMAINDER = {Zone.DEFENSE: 0.40, Zone.MIDFIELD: 0.63, Zone.ATTACK: 0.35}
CORNER_SHARE_OF_REMAINDER = 0.447
WIDTH_CORNER_FACTOR = {Width.NARROW: 0.95, Width.NORMAL: 1.0, Width.WIDE: 1.08}
ON_TARGET_RANGE = (0.152, 0.551)
SAVE_RANGE = (0.40, 0.95)

# Who takes the shot: chance per player of each line, multiplied by their skill.
OPEN_PLAY_SHOOTER_WEIGHTS = {"attack": 1.0, "midfield": 0.55, "defence": 0.08}
LONG_SHOT_SHOOTER_WEIGHTS = {"attack": 0.4, "midfield": 1.0, "defence": 0.1}
CORNER_SHOOTER_WEIGHTS = {"attack": 0.8, "midfield": 0.5, "defence": 1.0}
HEADER_SKILL_OFFSET = 3  # headers are harder to put away than shots with the foot

# Tactics trade-offs. Every option gives something and takes something; football_sim/scripts/balance_tactics.py
# checks that none is simply better than the neutral one between equal sides.
# An open game (both values multiply) means more shots at both ends, which favours the better side.
MENTALITY_OPENNESS = {Mentality.DEFENSIVE: 0.87, Mentality.BALANCED: 1.0, Mentality.OFFENSIVE: 1.13}
PRESSING_FATIGUE_FACTOR = {Pressing.LOW: 0.7, Pressing.MEDIUM: 1.0, Pressing.HIGH: 1.5}
TACTIC_MODIFIERS = {
    Mentality.DEFENSIVE: {"attack": -3, "midfield": 1, "defense": 8},
    Mentality.BALANCED: {},
    Mentality.OFFENSIVE: {"attack": 3, "midfield": -1, "defense": -8},
    Pressing.LOW: {"attack": -2, "midfield": -2, "defense": 4},
    Pressing.MEDIUM: {},
    Pressing.HIGH: {"attack": 2, "midfield": 3, "defense": -6},
    DefensiveLine.LOW: {"attack": -2, "defense": 2},
    DefensiveLine.MEDIUM: {},
    DefensiveLine.HIGH: {"attack": 2, "defense": -2},
    Width.NARROW: {"attack": -2, "midfield": 3},
    Width.NORMAL: {},
    Width.WIDE: {"attack": 2, "midfield": -3},
    Tempo.SLOW: {"attack": -2, "possession": 5},
    Tempo.NORMAL: {},
    Tempo.FAST: {"attack": 2, "possession": -5},
}

# Playing with fewer men: each missing player scales how often a side moves forward and shoots.
MAN_DOWN_FACTOR = 0.84
MAN_UP_FACTOR = 1.09

# Penalties
PENALTY_SHARE_OF_ATTACK_FOULS = 0.04
PENALTY_CONVERSION_RANGE = (0.62, 0.90)  # weakest to strongest taker against the keeper
PENALTY_MISS_ON_TARGET = 0.7  # share of missed penalties the keeper saves

# Substitutions made by simulated managers
TACTICAL_SUB_MINUTES = (60.0, 70.0, 80.0)
TACTICAL_SUB_MIN_GAIN = 0.3  # in attribute points, so fresh legs are not swapped for nothing
MAX_TACTICAL_SUBS = 3  # the rest are kept for injuries
VICTIM_INJURY_SHARE_FOUL = 0.7
VICTIM_INJURY_SHARE_TACKLE = 0.5

# Cards and injuries
YELLOW_CARD_BASE_PROBABILITY = 0.147
YELLOW_CARD_PRESSING_MODIFIER = {Pressing.LOW: -0.02, Pressing.MEDIUM: 0.0, Pressing.HIGH: 0.05}
YELLOW_CARD_MENTALITY_MODIFIER = {Mentality.DEFENSIVE: -0.01, Mentality.BALANCED: 0.0, Mentality.OFFENSIVE: 0.03}
BOOKED_PLAYER_CAUTION = 0.27
RED_CARD_DIRECT_PROBABILITY = 0.0002
INJURY_PROBABILITY_FOUL = 0.0095
INJURY_PROBABILITY_TACKLE = 0.0048
