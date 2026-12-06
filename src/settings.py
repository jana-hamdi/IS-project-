"""Shared settings for Bomb Maze."""

BOARD_ROWS = 11
BOARD_COLS = 11

EMPTY = 0
STONE = 1
WOOD = 2
EXIT = 3

# Coordinates are always (row, column).
PLAYER_START = (1, 1)
AI_START = (9, 9)
EXIT_POSITION = (5, 5)

# Prototype-inspired layout: fixed stone pillars + scattered destructible wood.
STONE_PROBABILITY = 0.08  # Kept for compatibility; fixed pillars are used by board.py.
HARD_WOOD_PROBABILITY = 0.24
SUPER_HARD_WOOD_PROBABILITY = 0.32
WOOD_PROBABILITY = HARD_WOOD_PROBABILITY  # Backwards-compatible alias.

MAX_GENERATION_ATTEMPTS = 2500

NORMAL_HEARTS = 3
SUPER_HARD_HEARTS = 1

BOMB_RANGE = 3
HARD_MIN_BOMBS = 2
SUPER_HARD_MIN_BOMBS = 3
HARD_MAX_BOMBS = 4
SUPER_HARD_MAX_BOMBS = 5

# Fairness tolerance for the weighted route estimate.
MAX_PATH_COST_DIFFERENCE = 7

DIRECTIONS = {
    "UP": (-1, 0),
    "DOWN": (1, 0),
    "LEFT": (0, -1),
    "RIGHT": (0, 1),
}
