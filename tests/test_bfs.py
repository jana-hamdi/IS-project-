
from src.ai.bfs import bfs


def create_board():
    return [
        [1, 1, 1, 1, 1],
        [1, 0, 0, 0, 1],
        [1, 0, 1, 0, 1],
        [1, 0, 0, 0, 1],
        [1, 1, 1, 1, 1]
    ]


# Test 1: BFS finds the shortest path
def test_bfs_finds_shortest_path():
    board = create_board()
    start = (1, 1)
    goal = (3, 3)

    path = bfs(board, start, goal)

    assert path[0] == start
    assert path[-1] == goal
    assert (2, 2) not in path
    assert len(path) - 1 == 4


# Test 2: No path exists
def test_bfs_returns_empty_when_no_path():
    board = [
        [1, 1, 1, 1, 1],
        [1, 0, 1, 0, 1],
        [1, 1, 1, 1, 1],
        [1, 0, 0, 0, 1],
        [1, 1, 1, 1, 1]
    ]

    path = bfs(board, (1, 1), (3, 3))

    assert path == []


# Test 3: Start and goal are the same
def test_bfs_start_equals_goal():
    board = create_board()
    start = (1, 1)

    path = bfs(board, start, start)

    assert path == [start]


# Test 4: Start is outside the board
def test_bfs_invalid_start():
    board = create_board()

    path = bfs(board, (-1, 1), (3, 3))

    assert path == []


# Test 5: Goal is outside the board
def test_bfs_invalid_goal():
    board = create_board()

    path = bfs(board, (1, 1), (5, 3))

    assert path == []


# Test 6: Start is a Stone
def test_bfs_start_is_stone():
    board = create_board()

    path = bfs(board, (2, 2), (3, 3))

    assert path == []


# Test 7: Goal is a Stone
def test_bfs_goal_is_stone():
    board = create_board()

    path = bfs(board, (1, 1), (2, 2))

    assert path == []


# Test 8: BFS avoids blocked cells
def test_bfs_avoids_blocked_cells():
    board = create_board()
    blocked = {(1, 2)}

    path = bfs(board, (1, 1), (3, 3), blocked)

    assert path
    assert (1, 2) not in path
    assert path[0] == (1, 1)
    assert path[-1] == (3, 3)


# Test 9: Start is blocked
def test_bfs_blocked_start():
    board = create_board()
    blocked = {(1, 1)}

    path = bfs(board, (1, 1), (3, 3), blocked)

    assert path == []


# Test 10: Goal is blocked
def test_bfs_blocked_goal():
    board = create_board()
    blocked = {(3, 3)}

    path = bfs(board, (1, 1), (3, 3), blocked)

    assert path == []


# Test 11: Path does not contain duplicate positions
def test_bfs_path_has_no_duplicates():
    board = create_board()

    path = bfs(board, (1, 1), (3, 3))

    assert len(path) == len(set(path))

