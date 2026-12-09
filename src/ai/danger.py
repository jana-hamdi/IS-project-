
from .bfs import bfs


def get_danger_zones(state):
    """
    Calculate all cells that may be affected by active bombs.

    Returns a set of dangerous positions.
    """

    danger_zones = set()

    for bomb in state.bombs:

        # Ignore bombs that have already exploded.
        if bomb.exploded:
            continue

        # Get the cells affected by this bomb.
        affected_cells = bomb.get_explosion_cells(state.board)

        danger_zones.update(affected_cells)

    return danger_zones


def is_ai_in_danger(state):
    """
    Check whether the AI is currently inside a bomb danger zone.
    """

    danger_zones = get_danger_zones(state)

    return state.ai.position in danger_zones


def find_escape_path(state):
    """
    Find the shortest path from the AI position
    to the nearest reachable safe cell.

    Returns a list of positions.
    Returns an empty list if no safe path exists.
    """

    start = state.ai.position

    danger_zones = get_danger_zones(state)

    # If the AI is already safe, no escape is needed.
    if start not in danger_zones:
        return [start]

    # Allow the AI to leave its current dangerous cell.
    # All other dangerous cells are blocked.
    blocked_cells = danger_zones - {start}

    best_path = []

    # Search for the nearest reachable safe cell.
    for row in range(len(state.board)):
        for col in range(len(state.board[0])):

            goal = (row, col)

            # Skip dangerous cells.
            if goal in danger_zones:
                continue

            path = bfs(
                state.board,
                start,
                goal,
                blocked_cells
            )

            if path:
                if not best_path or len(path) < len(best_path):
                    best_path = path

    return best_path


def find_nearest_safe_place(state):
    """
    Return the nearest reachable safe position.

    Returns None if no safe position can be reached.
    """

    path = find_escape_path(state)

    if not path:
        return None

    return path[-1]


def can_escape(state, seconds_per_move=0.5):
    """
    Check whether the AI has enough time to reach a safe cell.

    seconds_per_move is an estimated movement time for one cell.
    """

    # No danger means no escape is needed.
    if not is_ai_in_danger(state):
        return True

    path = find_escape_path(state)

    # No reachable safe path.
    if not path:
        return False

    # Calculate the estimated time needed to escape.
    number_of_steps = len(path) - 1
    escape_time = number_of_steps * seconds_per_move

    # Find the remaining time of active bombs.
    active_bombs = [
        bomb for bomb in state.bombs
        if not bomb.exploded
    ]

    if not active_bombs:
        return True

    nearest_explosion_time = min(
        bomb.remaining_time()
        for bomb in active_bombs
    )

    return escape_time < nearest_explosion_time
