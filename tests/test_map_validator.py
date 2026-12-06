
import pytest

from src.map_validator import (
    in_bounds,
    get_neighbors,
    bfs_path,
    calculate_path_cost,
    minimum_bomb_count,
    validate_map,
)

from src.settings import (
    BOARD_ROWS,
    BOARD_COLS,
    EMPTY,
    STONE,
    WOOD,
    EXIT,
)


@pytest.fixture
def empty_board():
    return [
        [EMPTY for _ in range(BOARD_COLS)]
        for _ in range(BOARD_ROWS)
    ]


def test_in_bounds(empty_board):
    assert in_bounds((0, 0), empty_board)
    assert in_bounds((10, 10), empty_board)
    assert not in_bounds((-1, 0), empty_board)
    assert not in_bounds((11, 5), empty_board)


def test_get_neighbors_ignores_stone(empty_board):
    empty_board[4][5] = STONE

    neighbors = get_neighbors((5, 5), empty_board)

    assert (4, 5) not in neighbors
    assert (6, 5) in neighbors
    assert (5, 4) in neighbors
    assert (5, 6) in neighbors


def test_bfs_finds_path(empty_board):
    start = (1, 1)
    goal = (1, 3)

    path = bfs_path(start, goal, empty_board)

    assert path is not None
    assert path[0] == start
    assert path[-1] == goal


def test_bfs_treats_wood_as_passable(empty_board):
    start = (1, 1)
    goal = (1, 3)

    empty_board[1][2] = WOOD

    path = bfs_path(start, goal, empty_board)

    assert path is not None
    assert (1, 2) in path


def test_bfs_returns_none_when_blocked(empty_board):
    start = (5, 2)
    goal = (5, 8)

    for row in range(BOARD_ROWS):
        empty_board[row][5] = STONE

    assert bfs_path(start, goal, empty_board) is None


def test_bfs_rejects_invalid_positions(empty_board):
    assert bfs_path((-1, 0), (1, 1), empty_board) is None
    assert bfs_path((1, 1), (11, 1), empty_board) is None


def test_path_cost_on_empty_board(empty_board):
    assert calculate_path_cost((1, 1), (1, 3), empty_board) == 2


def test_wood_increases_path_cost(empty_board):
    # Make all cells Stone to prevent alternative paths.
    for row in range(BOARD_ROWS):
        for col in range(BOARD_COLS):
            empty_board[row][col] = STONE

    empty_board[1][1] = EMPTY
    empty_board[1][2] = WOOD
    empty_board[1][3] = EMPTY

    cost = calculate_path_cost(
        (1, 1),
        (1, 3),
        empty_board
    )

    assert cost == 8


def test_path_cost_returns_none_when_blocked(empty_board):
    for row in range(BOARD_ROWS):
        empty_board[row][5] = STONE

    assert calculate_path_cost((5, 2), (5, 8), empty_board) is None


def test_minimum_bomb_count_for_one_wood(empty_board):
    # Create a narrow path with no alternative route.
    for row in range(BOARD_ROWS):
        for col in range(BOARD_COLS):
            empty_board[row][col] = STONE

    start = (5, 1)
    goal = (5, 3)

    empty_board[5][1] = EMPTY
    empty_board[5][2] = WOOD
    empty_board[5][3] = EMPTY

    # Safe escape cells for the bomb.
    empty_board[4][1] = EMPTY
    empty_board[4][2] = EMPTY

    count = minimum_bomb_count(
        start,
        goal,
        empty_board,
        blast_range=3,
        max_bombs=5
    )

    assert count == 1


def test_minimum_bomb_count_without_obstacles(empty_board):
    count = minimum_bomb_count(
        (1, 1),
        (1, 3),
        empty_board,
        blast_range=3,
        max_bombs=5
    )

    assert count == 0


def test_minimum_bomb_count_with_permanent_barrier(empty_board):
    for row in range(BOARD_ROWS):
        empty_board[row][5] = STONE

    assert minimum_bomb_count(
        (5, 2),
        (5, 8),
        empty_board,
        blast_range=3,
        max_bombs=5
    ) is None


def test_validate_map_rejects_wrong_board_size(empty_board):
    invalid_board = empty_board[:-1]

    result = validate_map(
        invalid_board,
        (1, 1),
        (9, 9),
        (5, 5)
    )

    assert not result["valid"]
    assert "Board must have 11 rows." in result["reasons"]


def test_validate_map_rejects_missing_exit(empty_board):
    result = validate_map(
        empty_board,
        (1, 1),
        (9, 9),
        (5, 5)
    )

    assert not result["valid"]
    assert "The EXIT tile is missing." in result["reasons"]


def test_validate_map_rejects_same_spawn(empty_board):
    empty_board[5][5] = EXIT

    result = validate_map(
        empty_board,
        (1, 1),
        (1, 1),
        (5, 5)
    )

    assert not result["valid"]
    assert "Player and AI cannot start in the same cell." in result["reasons"]


def test_validate_map_rejects_spawn_inside_stone(empty_board):
    empty_board[1][1] = STONE
    empty_board[5][5] = EXIT

    result = validate_map(
        empty_board,
        (1, 1),
        (9, 9),
        (5, 5)
    )

    assert not result["valid"]
    assert any(
        "player_start is inside a stone wall." in reason
        for reason in result["reasons"]
    )
