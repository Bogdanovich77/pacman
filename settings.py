"""
settings.py -- Single source of truth for all Pac-Man game constants.

All gameplay values are transcribed from the original arcade game.
No magic numbers should appear in game code; reference this module instead.
"""

from enum import IntEnum

# ---------------------------------------------------------------------------
# Display
# ---------------------------------------------------------------------------
TILE_SIZE = 16
COLS = 28
ROWS = 31          # Playfield rows (maze area)
HUD_ROWS = 5       # Extra rows below playfield for score/lives display
LOGICAL_WIDTH = TILE_SIZE * COLS            # 448
LOGICAL_HEIGHT = TILE_SIZE * (ROWS + HUD_ROWS)  # 576
FPS = 60

# ---------------------------------------------------------------------------
# Timing
# ---------------------------------------------------------------------------
FIXED_DT = 1.0 / 60.0
MAX_FRAME_TIME = 0.25  # Cap accumulator to prevent spiral of death

# ---------------------------------------------------------------------------
# Colors (RGB tuples)
# ---------------------------------------------------------------------------
BLACK        = (0, 0, 0)
WHITE        = (255, 255, 255)
MAZE_BLUE    = (33, 33, 255)
PAC_YELLOW   = (255, 255, 0)
BLINKY_RED   = (255, 0, 0)
PINKY_PINK   = (255, 184, 255)
INKY_CYAN    = (0, 255, 255)
CLYDE_ORANGE = (255, 184, 82)
GHOST_SCARED = (33, 33, 255)
GHOST_WHITE  = (255, 255, 255)
PELLET_COLOR = (255, 184, 174)

# ---------------------------------------------------------------------------
# Tile types
# ---------------------------------------------------------------------------
EMPTY        = 0
WALL         = 1
PELLET       = 2
POWER_PELLET = 3
GHOST_DOOR   = 4
TUNNEL       = 5

# ---------------------------------------------------------------------------
# Directions
# ---------------------------------------------------------------------------
class Direction(IntEnum):
    UP    = 0
    LEFT  = 1
    DOWN  = 2
    RIGHT = 3

UP    = Direction.UP
DOWN  = Direction.DOWN
LEFT  = Direction.LEFT
RIGHT = Direction.RIGHT

# Direction vectors: (dx, dy) in pixels-per-unit
DIRECTION_VECTORS = {
    Direction.UP:    (0, -1),
    Direction.DOWN:  (0, 1),
    Direction.LEFT:  (-1, 0),
    Direction.RIGHT: (1, 0),
}

# Opposite directions (for reversal checks)
OPPOSITE_DIRECTION = {
    Direction.UP:    Direction.DOWN,
    Direction.DOWN:  Direction.UP,
    Direction.LEFT:  Direction.RIGHT,
    Direction.RIGHT: Direction.LEFT,
}

# ---------------------------------------------------------------------------
# Base speed
# ---------------------------------------------------------------------------
# Original arcade: Pac-Man at 100% traverses the 28-tile-wide maze in
# approximately 28 * 16 / 75.7575... ~= 5.914 seconds.
# 75.7575... px/sec is the canonical base speed.
BASE_SPEED = 75.75757575757576  # pixels per second (~1.2626 px/frame at 60fps)

# ---------------------------------------------------------------------------
# Input buffer
# ---------------------------------------------------------------------------
INPUT_BUFFER_FRAMES = 8  # Queued direction expires after 8 frames (~133ms)

# ---------------------------------------------------------------------------
# Pellet / eating pause
# ---------------------------------------------------------------------------
TOTAL_PELLETS = 244  # 240 small pellets + 4 power pellets
PELLET_PAUSE_FRAMES = 1    # Pac-Man freezes 1 frame after eating a pellet
POWER_PELLET_PAUSE_FRAMES = 3  # 3 frames after eating a power pellet

# ---------------------------------------------------------------------------
# Power pellet flash rate
# ---------------------------------------------------------------------------
POWER_PELLET_FLASH_FRAMES = 10  # Toggle visibility every ~10 frames (~6 Hz)

# ---------------------------------------------------------------------------
# Helper: level bracket lookup
# ---------------------------------------------------------------------------
def get_level_bracket(level: int) -> str:
    """Map a 1-based level number to the bracket key used in speed/timing tables.

    Returns one of: '1', '2-4', '5-20', '21+'
    """
    if level <= 0:
        raise ValueError(f"Level must be >= 1, got {level}")
    if level == 1:
        return "1"
    if level <= 4:
        return "2-4"
    if level <= 20:
        return "5-20"
    return "21+"


# ---------------------------------------------------------------------------
# Pac-Man speed table
# ---------------------------------------------------------------------------
# Keys are level brackets from get_level_bracket().
# Values: (normal_pct, eating_pct) as fractions of BASE_SPEED.
PACMAN_SPEED_TABLE = {
    "1":    (0.80, 0.71),
    "2-4":  (0.90, 0.79),
    "5-20": (1.00, 0.87),
    "21+":  (0.90, 0.79),
}

# Pac-Man frightened speed (same across all levels)
PACMAN_FRIGHT_SPEED_TABLE = {
    "1":    (0.90, 0.79),
    "2-4":  (0.95, 0.83),
    "5-20": (1.00, 0.87),
    "21+":  (1.00, 0.87),
}

# ---------------------------------------------------------------------------
# Ghost speed table
# ---------------------------------------------------------------------------
# Values: (normal_pct, tunnel_pct, frightened_pct, eaten_pct) of BASE_SPEED.
# At level 21+, frightened_pct is 0.0 because ghosts never turn frightened.
GHOST_SPEED_TABLE = {
    "1":    (0.75, 0.40, 0.50, 1.50),
    "2-4":  (0.85, 0.45, 0.55, 1.50),
    "5-20": (0.95, 0.50, 0.60, 1.50),
    "21+":  (0.95, 0.50, 0.00, 1.50),
}

# ---------------------------------------------------------------------------
# Scatter / Chase mode timing
# ---------------------------------------------------------------------------
# Each entry is a list of (mode, duration_seconds) tuples.
# "scatter" and "chase" alternate. The final chase phase is permanent (None).
# Timer pauses during frightened mode and resumes when it ends.
SCATTER_CHASE_TIMING = {
    "1": [
        ("scatter", 7),
        ("chase", 20),
        ("scatter", 7),
        ("chase", 20),
        ("scatter", 5),
        ("chase", 20),
        ("scatter", 5),
        ("chase", None),  # Permanent
    ],
    "2-4": [
        ("scatter", 7),
        ("chase", 20),
        ("scatter", 7),
        ("chase", 20),
        ("scatter", 5),
        ("chase", 1033),
        ("scatter", FIXED_DT),  # 1/60s -- effectively instant
        ("chase", None),  # Permanent
    ],
    "5-20": [
        ("scatter", 5),
        ("chase", 20),
        ("scatter", 5),
        ("chase", 20),
        ("scatter", 5),
        ("chase", 1037),
        ("scatter", FIXED_DT),  # 1/60s -- effectively instant
        ("chase", None),  # Permanent
    ],
    "21+": [
        ("scatter", 5),
        ("chase", 20),
        ("scatter", 5),
        ("chase", 20),
        ("scatter", 5),
        ("chase", 1037),
        ("scatter", FIXED_DT),  # 1/60s -- effectively instant
        ("chase", None),  # Permanent
    ],
}

# ---------------------------------------------------------------------------
# Frightened mode duration
# ---------------------------------------------------------------------------
# Dict keyed by level number -> (duration_seconds, num_flashes).
# Levels 17 and 19+ have 0s duration: ghosts never turn blue.
FRIGHTENED_DURATION = {
    1:  (6, 5),
    2:  (5, 5),
    3:  (4, 5),
    4:  (3, 5),
    5:  (2, 5),
    6:  (5, 5),
    7:  (2, 5),
    8:  (2, 5),
    9:  (1, 3),
    10: (5, 5),
    11: (2, 5),
    12: (1, 3),
    13: (1, 3),
    14: (3, 5),
    15: (1, 3),
    16: (1, 3),
    17: (0, 0),
    18: (1, 3),
    # 19+ all have 0 duration, 0 flashes
}

# Default for levels >= 19 (no frightened mode)
FRIGHTENED_DURATION_DEFAULT = (0, 0)


def get_frightened_duration(level: int) -> tuple[int, int]:
    """Return (seconds, flashes) for frightened mode at the given level."""
    return FRIGHTENED_DURATION.get(level, FRIGHTENED_DURATION_DEFAULT)


# ---------------------------------------------------------------------------
# Cruise Elroy thresholds (Blinky acceleration)
# ---------------------------------------------------------------------------
# Values: (elroy1_dots_left, elroy1_speed_pct, elroy2_dots_left, elroy2_speed_pct)
# "dots_left" means remaining dots in the maze.
CRUISE_ELROY_TABLE = {
    "1":    (20, 0.80, 10, 0.85),
    "2":    (30, 0.90, 15, 0.95),
    "3-4":  (40, 0.90, 20, 0.95),
    "5+":   (40, 1.00, 20, 1.05),
}


def get_cruise_elroy_bracket(level: int) -> str:
    """Map a 1-based level number to Cruise Elroy table bracket key."""
    if level == 1:
        return "1"
    if level == 2:
        return "2"
    if level <= 4:
        return "3-4"
    return "5+"


# ---------------------------------------------------------------------------
# Ghost house release thresholds
# ---------------------------------------------------------------------------
# Personal dot counters: dots Pac-Man must eat before ghost exits.
# Blinky is always outside. Order: Pinky -> Inky -> Clyde.
# Key: level number -> (pinky_dots, inky_dots, clyde_dots)
GHOST_HOUSE_DOT_COUNTERS = {
    1: (0, 30, 60),
    2: (0, 0, 50),
    3: (0, 0, 0),   # Level 3+: all exit immediately
}

# Default for level 3+
GHOST_HOUSE_DOT_COUNTERS_DEFAULT = (0, 0, 0)


def get_ghost_house_dot_counters(level: int) -> tuple[int, int, int]:
    """Return (pinky_dots, inky_dots, clyde_dots) for the given level."""
    if level >= 3:
        return GHOST_HOUSE_DOT_COUNTERS_DEFAULT
    return GHOST_HOUSE_DOT_COUNTERS.get(level, GHOST_HOUSE_DOT_COUNTERS_DEFAULT)


# Global counter thresholds (used after life loss)
# When a life is lost, the system switches to this global counter.
# Pac-Man eats dots and the counter increments; ghosts exit at these thresholds.
GLOBAL_DOT_COUNTER_PINKY = 7
GLOBAL_DOT_COUNTER_INKY = 17
GLOBAL_DOT_COUNTER_CLYDE = 32

# Backup timer: force-release next ghost if Pac-Man hasn't eaten a dot.
GHOST_HOUSE_BACKUP_TIMER = {
    "1-4": 4.0,   # 4 seconds for levels 1-4
    "5+":  3.0,   # 3 seconds for levels 5+
}


def get_ghost_house_backup_timer(level: int) -> float:
    """Return the backup timer duration in seconds for ghost house release."""
    if level <= 4:
        return GHOST_HOUSE_BACKUP_TIMER["1-4"]
    return GHOST_HOUSE_BACKUP_TIMER["5+"]


# ---------------------------------------------------------------------------
# Scoring
# ---------------------------------------------------------------------------
PELLET_SCORE = 10
POWER_PELLET_SCORE = 50
GHOST_CHAIN_SCORES = (200, 400, 800, 1600)
EXTRA_LIFE_SCORE = 10000

# ---------------------------------------------------------------------------
# Fruit table
# ---------------------------------------------------------------------------
# Key: level number -> (name, score)
# Fruit appears at 70 and 170 pellets eaten, disappears after ~9-10 seconds.
FRUIT_TABLE = {
    1:  ("cherry", 100),
    2:  ("strawberry", 300),
    3:  ("orange", 500),
    4:  ("orange", 500),
    5:  ("apple", 700),
    6:  ("apple", 700),
    7:  ("melon", 1000),
    8:  ("melon", 1000),
    9:  ("galaxian", 2000),
    10: ("galaxian", 2000),
    11: ("bell", 3000),
    12: ("bell", 3000),
    # Level 13+ always use key
}

FRUIT_TABLE_DEFAULT = ("key", 5000)

FRUIT_APPEAR_PELLETS = (70, 170)  # Pellets eaten counts that trigger fruit
FRUIT_DISPLAY_SECONDS = 9.5       # Fruit disappears after ~9-10 seconds


def get_fruit(level: int) -> tuple[str, int]:
    """Return (fruit_name, fruit_score) for the given level."""
    return FRUIT_TABLE.get(level, FRUIT_TABLE_DEFAULT)


# ---------------------------------------------------------------------------
# Entity start positions (tile coordinates: col, row)
# ---------------------------------------------------------------------------
# Pac-Man starts at tile (14, 23), facing LEFT -- center-bottom of the maze
PACMAN_START_TILE = (14, 23)
PACMAN_START_DIR = Direction.LEFT

# Ghost start positions (tile coordinates)
# Blinky starts outside the house, others inside
BLINKY_START_TILE = (14, 11)   # Just above ghost house, outside
PINKY_START_TILE  = (14, 14)   # Center of ghost house
INKY_START_TILE   = (12, 14)   # Left side of ghost house
CLYDE_START_TILE  = (16, 14)   # Right side of ghost house

# Ghost house door tile (where ghosts exit)
GHOST_HOUSE_DOOR_TILE = (14, 12)

# Ghost scatter target corners (outside the playfield to cause corner-looping)
BLINKY_SCATTER_TARGET = (25, -3)   # Top-right
PINKY_SCATTER_TARGET  = (2, -3)    # Top-left
INKY_SCATTER_TARGET   = (27, 31)   # Bottom-right
CLYDE_SCATTER_TARGET  = (0, 31)    # Bottom-left

# No-upward zones: two tiles above the ghost house where ghosts cannot turn up
# These are the specific intersections (tile coords) where upward turns are forbidden
NO_UPWARD_TILES = {
    (12, 11), (15, 11),
    (12, 23), (15, 23),
}

# ---------------------------------------------------------------------------
# Tunnel row
# ---------------------------------------------------------------------------
TUNNEL_ROW = 14  # Row where the tunnel wrap-around occurs

# ---------------------------------------------------------------------------
# Sound channels
# ---------------------------------------------------------------------------
CH_INTRO       = 0
CH_MUNCH       = 1
CH_SIREN       = 2
CH_GHOST_EATEN = 3
CH_DEATH       = 4
CH_EXTRA_LIFE  = 5

# ---------------------------------------------------------------------------
# Play phase durations (in frames at 60fps)
# ---------------------------------------------------------------------------
READY_DURATION_START = 120    # ~2s at level start (after intro)
READY_DURATION_DEATH = 60     # ~1s after life loss
GHOST_EATEN_FREEZE_FRAMES = 60   # ~1s freeze on ghost eaten
DEATH_FREEZE_FRAMES = 60         # ~1s freeze before death animation
DEATH_ANIMATION_FRAMES = 100     # 10 frames at 6fps = ~1.67s
DEATH_POST_FRAMES = 30           # ~0.5s pause after death animation
LEVEL_CLEAR_FREEZE_FRAMES = 60   # ~1s freeze before flash
LEVEL_CLEAR_FLASH_FRAMES = 120   # ~2s maze flash animation
LEVEL_CLEAR_FLASH_INTERVAL = 15  # Toggle blue/white every 15 frames
LEVEL_CLEAR_PAUSE_FRAMES = 60    # ~1s pause after flash

# ---------------------------------------------------------------------------
# High scores
# ---------------------------------------------------------------------------
HIGH_SCORE_FILE = "~/.pacman/highscores.json"
MAX_HIGH_SCORES = 10
