"""Prototype-inspired random board generation without player-isolating barriers."""

import random

from .settings import (
    BOARD_ROWS, BOARD_COLS, EMPTY, STONE, WOOD, EXIT,
    PLAYER_START, AI_START, EXIT_POSITION,
    HARD_WOOD_PROBABILITY, SUPER_HARD_WOOD_PROBABILITY,
    MAX_GENERATION_ATTEMPTS, BOMB_RANGE,
    HARD_MIN_BOMBS, SUPER_HARD_MIN_BOMBS,
    HARD_MAX_BOMBS, SUPER_HARD_MAX_BOMBS,
    MAX_PATH_COST_DIFFERENCE,
)
from .map_validator import validate_map


# Prototype spawn safety: keep first movement/escape cells clear.
SAFE_SPAWN_CELLS = {
    (1, 1), (1, 2), (2, 1), (1, 3), (3, 1),
    (9, 9), (9, 8), (8, 9), (9, 7), (7, 9),
}


def create_empty_board():
    board = [[EMPTY for _ in range(BOARD_COLS)] for _ in range(BOARD_ROWS)]

    # Solid outer border, as in the prototype.
    for i in range(BOARD_ROWS):
        board[i][0] = STONE
        board[i][BOARD_COLS - 1] = STONE
    for j in range(BOARD_COLS):
        board[0][j] = STONE
        board[BOARD_ROWS - 1][j] = STONE

    # Fixed stone pillars on even/even interior coordinates.
    # They create tactical cover and corridors, not a wall dividing the arena.
    for row in range(2, BOARD_ROWS - 1, 2):
        for col in range(2, BOARD_COLS - 1, 2):
            board[row][col] = STONE

    return board


def _is_spawn_safe(position):
    return position in SAFE_SPAWN_CELLS or position in (PLAYER_START, AI_START)


def generate_random_wood(board, difficulty, rng):
    """Scatter destructible crates across the whole arena; no full-row barriers."""
    probability = (HARD_WOOD_PROBABILITY if difficulty == "HARD"
                   else SUPER_HARD_WOOD_PROBABILITY)

    for row in range(1, BOARD_ROWS - 1):
        for col in range(1, BOARD_COLS - 1):
            pos = (row, col)
            if board[row][col] != EMPTY or _is_spawn_safe(pos):
                continue
            if pos == EXIT_POSITION:
                continue
            if rng.random() < probability:
                board[row][col] = WOOD


def place_exit_and_ring(board):
    """Place central exit and four destructible wooden approach tiles."""
    er, ec = EXIT_POSITION
    board[er][ec] = EXIT
    for pos in ((er - 1, ec), (er + 1, ec), (er, ec - 1), (er, ec + 1)):
        r, c = pos
        # These cells are guaranteed not to be fixed pillars for the 11x11 map.
        board[r][c] = WOOD


def _requirements(difficulty):
    if difficulty == "HARD":
        return HARD_MIN_BOMBS, HARD_MAX_BOMBS
    if difficulty == "SUPER_HARD":
        return SUPER_HARD_MIN_BOMBS, SUPER_HARD_MAX_BOMBS
    raise ValueError("difficulty must be 'HARD' or 'SUPER_HARD'")


def create_board(seed=None, difficulty="HARD", max_attempts=None):
    """Return (board, validation_result), preserving the team's existing interface.

    HARD/SUPER_HARD use the same open, shared arena layout. SUPER_HARD increases
    wood density and the minimum number of required safe detonations.
    """
    difficulty = difficulty.upper()
    min_bombs, max_bombs = _requirements(difficulty)
    attempts = max_attempts or MAX_GENERATION_ATTEMPTS
    rng = random.Random(seed)

    for attempt in range(1, attempts + 1):
        board = create_empty_board()
        generate_random_wood(board, difficulty, rng)
        place_exit_and_ring(board)

        result = validate_map(
            board,
            PLAYER_START,
            AI_START,
            EXIT_POSITION,
            min_bombs=min_bombs,
            max_bombs=max_bombs,
            max_cost_difference=MAX_PATH_COST_DIFFERENCE,
            blast_range=BOMB_RANGE,
            min_shared_cells=12,
            min_attack_lanes=2,
        )

        if result["valid"]:
            result["generation_attempt"] = attempt
            result["difficulty"] = difficulty
            print(f"Valid {difficulty} map generated after {attempt} attempt(s).")
            return board, result

    raise RuntimeError(
        f"Could not generate a valid {difficulty} map after {attempts} attempts. "
        "The map constraints may be too strict for the current settings."
    )


def print_board(board):
    symbols = {EMPTY: ".", STONE: "#", WOOD: "W", EXIT: "E"}
    for row in board:
        print(" ".join(symbols.get(tile, "?") for tile in row))


if __name__ == "__main__":
    for level in ("HARD", "SUPER_HARD"):
        print(f"\\n--- {level} ---")
        generated, validation = create_board(difficulty=level)
        print_board(generated)
        print(validation)
