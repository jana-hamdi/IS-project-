
from collections import deque

from ..settings import DIRECTIONS
from ..player import is_walkable


def get_neighbors(board, position, blocked=None):
    """
    Return all valid neighboring cells.
    """

    if blocked is None:
        blocked = set()
    else:
        blocked = set(blocked)

    row, col = position
    neighbors = []

    for dr, dc in DIRECTIONS.values():
        new_position = (row + dr, col + dc)

        if (
            new_position not in blocked
            and is_walkable(new_position, board)
        ):
            neighbors.append(new_position)

    return neighbors


def bfs(board, start, goal, blocked=None):
    """
    Find the shortest path from start to goal using BFS.
    Returns a list of positions.
    Returns an empty list if no path exists.
    """

    if not is_walkable(start, board):
        return []

    if not is_walkable(goal, board):
        return []

    blocked = set(blocked or [])

    if start in blocked or goal in blocked:
        return []

    queue = deque([start])
    visited = {start}
    parent = {start: None}

    while queue:
        current = queue.popleft()

        if current == goal:
            path = []

            while current is not None:
                path.append(current)
                current = parent[current]

            return path[::-1]

        for neighbor in get_neighbors(board, current, blocked):
            if neighbor not in visited:
                visited.add(neighbor)
                parent[neighbor] = current
                queue.append(neighbor)

    return []
