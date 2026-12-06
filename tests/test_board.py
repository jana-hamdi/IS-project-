
import pytest

from src.board import create_board
from src.settings import (
    BOARD_ROWS,
    BOARD_COLS,
    EMPTY,
    STONE,
    WOOD,
    EXIT,
    PLAYER_START,
    AI_START,
    EXIT_POSITION,
    MAX_PATH_COST_DIFFERENCE,
)


# Generate a valid map for the requested difficulty.
@pytest.fixture
def hard_map():
    return create_board(seed=42, difficulty="HARD")


@pytest.fixture
def super_hard_map():
    return create_board(seed=42, difficulty="SUPER_HARD")


# 1. Test that the generated board has the correct dimensions.
@pytest.mark.parametrize(
    "difficulty",
    ["HARD", "SUPER_HARD"]
)
def test_board_dimensions(difficulty):
    board, result = create_board(
        seed=42,
        difficulty=difficulty
    )

    assert len(board) == BOARD_ROWS

    for row in board:
        assert len(row) == BOARD_COLS


# 2. Test that all outer border cells are Stone.
def test_board_has_stone_borders(hard_map):
    board, result = hard_map

    for col in range(BOARD_COLS):
        assert board[0][col] == STONE
        assert board[BOARD_ROWS - 1][col] == STONE

    for row in range(BOARD_ROWS):
        assert board[row][0] == STONE
        assert board[row][BOARD_COLS - 1] == STONE


# 3. Test that the player and AI spawn positions are empty.
def test_spawn_positions_are_safe(hard_map):
    board, result = hard_map

    player_row, player_col = PLAYER_START
    ai_row, ai_col = AI_START

    assert board[player_row][player_col] == EMPTY
    assert board[ai_row][ai_col] == EMPTY


# 4. Test that the Exit is placed at its configured position.
def test_exit_is_in_correct_position(hard_map):
    board, result = hard_map

    row, col = EXIT_POSITION

    assert board[row][col] == EXIT


# 5. Test that spawn positions are different.
def test_player_and_ai_have_different_spawn_positions():
    assert PLAYER_START != AI_START


# 6. Test that the generated map passes validation.
@pytest.mark.parametrize(
    "difficulty",
    ["HARD", "SUPER_HARD"]
)
def test_generated_map_is_valid(difficulty):
    board, result = create_board(
        seed=42,
        difficulty=difficulty
    )

    assert result["valid"] is True


# 7. Test the required bomb count for each difficulty.
@pytest.mark.parametrize(
    "difficulty, expected_minimum",
    [
        ("HARD", 2),
        ("SUPER_HARD", 3),
    ]
)
def test_required_bomb_count(difficulty, expected_minimum):
    board, result = create_board(
        seed=42,
        difficulty=difficulty
    )

    assert result["required_min_bombs"] == expected_minimum

    assert result["player_min_bombs"] >= expected_minimum
    assert result["ai_min_bombs"] >= expected_minimum


# 8. Test that the allowed maximum is correct.
@pytest.mark.parametrize(
    "difficulty, expected_maximum",
    [
        ("HARD", 4),
        ("SUPER_HARD", 5),
    ]
)
def test_allowed_maximum_bombs(difficulty, expected_maximum):
    board, result = create_board(
        seed=42,
        difficulty=difficulty
    )

    assert result["allowed_max_bombs"] == expected_maximum

    assert result["player_min_bombs"] <= expected_maximum
    assert result["ai_min_bombs"] <= expected_maximum


# 9. Test that the two players have reasonably fair routes.
def test_map_route_fairness(hard_map):
    board, result = hard_map

    assert result["fairness_difference"] <= MAX_PATH_COST_DIFFERENCE


# 10. Test that the map has enough shared arena space.
def test_map_has_shared_arena(hard_map):
    board, result = hard_map

    assert result["shared_arena_cells"] >= 12


# 11. Test that the map has potential attack lanes.
def test_map_has_attack_lanes(hard_map):
    board, result = hard_map

    assert result["potential_attack_lanes"] >= 2


# 12. Test that the same seed generates the same board.
def test_same_seed_generates_same_board():
    board1, result1 = create_board(
        seed=123,
        difficulty="HARD"
    )

    board2, result2 = create_board(
        seed=123,
        difficulty="HARD"
    )

    assert board1 == board2
