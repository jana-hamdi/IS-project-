
import heapq

from ..settings import (
    EMPTY,
    STONE,
    WOOD,
    EXIT,
    DIRECTIONS,
)


# Movement costs
EMPTY_COST = 1
EXIT_COST = 1
WOOD_COST = 7


def manhattan_distance(start, goal):
    """Calculate Manhattan distance between two positions."""
    return (
        abs(start[0] - goal[0])
        + abs(start[1] - goal[1])
    )


def in_bounds(position, board):
    """Check whether a position is inside the board."""
    row, col = position

    return (
        0 <= row < len(board)
        and 0 <= col < len(board[row])
    )


def get_neighbors(position, board):
    """Return valid neighboring cells."""
    row, col = position

    for dr, dc in DIRECTIONS.values():
        neighbor = (row + dr, col + dc)

        if in_bounds(neighbor, board):
            yield neighbor


def get_movement_cost(board, position):
    """Return the movement cost of entering a cell."""
    row, col = position
    tile = board[row][col]

    if tile == WOOD:
        return WOOD_COST

    if tile == EXIT:
        return EXIT_COST

    return EMPTY_COST


def reconstruct_path(came_from, current):
    """Reconstruct the path from start to goal."""
    path = [current]

    while current in came_from:
        current = came_from[current]
        path.append(current)

    path.reverse()
    return path


def astar(board, start, goal, allow_wood=True, blocked=None):
    """
    Find the lowest-cost path using A*.

    Args:
        board: 2D grid.
        start: Starting position (row, column).
        goal: Target position (row, column).
        allow_wood: Whether Wood cells can be included in the path.
        blocked: Additional positions that cannot be crossed.

    Returns:
        List of positions from start to goal, including both.
        Returns [] if no path exists or inputs are invalid.
    """

    blocked = blocked or set()

    # Validate board
    if not board or not board[0]:
        return []

    # Validate start and goal
    if not in_bounds(start, board) or not in_bounds(goal, board):
        return []

    if start in blocked or goal in blocked:
        return []

    # If start and goal are the same position
    if start == goal:
        return [start]

    goal_tile = board[goal[0]][goal[1]]

    if goal_tile == STONE:
        return []

    if goal_tile == WOOD and not allow_wood:
        return []

    # Priority queue: (F cost, H cost, G cost, position)
    frontier = []

    start_h = manhattan_distance(start, goal)

    heapq.heappush(
        frontier,
        (start_h, start_h, 0, start)
    )

    came_from = {}
    g_cost = {start: 0}

    while frontier:

        _, _, current_g, current = heapq.heappop(frontier)

        # Skip outdated queue entries
        if current_g != g_cost[current]:
            continue

        # Goal reached
        if current == goal:
            return reconstruct_path(came_from, current)

        # Explore neighbors
        for neighbor in get_neighbors(current, board):

            if neighbor in blocked:
                continue

            row, col = neighbor
            tile = board[row][col]

            # Stone is always impassable
            if tile == STONE:
                continue

            # Wood can be excluded when needed
            if tile == WOOD and not allow_wood:
                continue

            # Calculate G cost
            new_g = (
                g_cost[current]
                + get_movement_cost(board, neighbor)
            )

            if neighbor not in g_cost or new_g < g_cost[neighbor]:

                g_cost[neighbor] = new_g
                came_from[neighbor] = current

                # Calculate H and F costs
                h_cost = manhattan_distance(neighbor, goal)
                f_cost = new_g + h_cost

                heapq.heappush(
                    frontier,
                    (f_cost, h_cost, new_g, neighbor)
                )

    return []
