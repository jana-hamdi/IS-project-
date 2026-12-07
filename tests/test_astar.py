
from src.ai.astar import astar, manhattan_distance
from src.settings import EMPTY, STONE, WOOD, EXIT


def create_test_board(size=5):
    return [[EMPTY for _ in range(size)] for _ in range(size)]

def calculate_path_cost(board, path):
    cost = 0

    # Skip the starting position because it is not a movement
    for row, col in path[1:]:
        if board[row][col] == WOOD:
            cost += 7
        else:
            cost += 1

    return cost


def test_manhattan_distance():
    assert manhattan_distance((0, 0), (3, 4)) == 7


def test_open_map():
    board = create_test_board()

    path = astar(board, (0, 0), (2, 2))

    assert path
    assert path[0] == (0, 0)
    assert path[-1] == (2, 2)
    assert len(path) == 5


def test_avoid_stone():
    board = create_test_board()

    board[1][0] = STONE
    board[0][1] = STONE

    path = astar(board, (0, 0), (2, 2))

    assert path == []


def test_wood_has_higher_cost():
    board = create_test_board()

    board[2][1] = WOOD
    board[2][2] = WOOD
    board[2][3] = WOOD

    path = astar(board, (2, 0), (2, 4))

    assert path
    assert all(board[r][c] != WOOD for r, c in path)


def test_wood_can_be_blocked():
    board = create_test_board()

    board[1][1] = WOOD

    path = astar(
        board,
        (1, 0),
        (1, 2),
        allow_wood=False
    )

    assert path
    assert all(board[r][c] != WOOD for r, c in path)


def test_no_path():
    board = create_test_board()

    board[0][1] = STONE
    board[1][0] = STONE

    path = astar(board, (0, 0), (4, 4))

    assert path == []


def test_exit_cost():
    board = create_test_board()
    board[2][2] = EXIT

    path = astar(board, (2, 0), (2, 2))

    assert path
    assert calculate_path_cost(board, path) == 2


def test_blocked_positions():
    board = create_test_board()

    path = astar(
        board,
        (2, 0),
        (2, 2),
        blocked={(2, 1)}
    )

    assert path
    assert (2, 1) not in path
