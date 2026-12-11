
from collections import deque

from ..settings import DIRECTIONS
from ..player import is_walkable


def get_danger_zones(state):
    """Return all cells that will be affected by active bombs."""

    danger_zones = set()

    for bomb in state.bombs:

        if bomb.exploded:
            continue

        affected_cells = bomb.get_explosion_cells(state.board)
        danger_zones.update(affected_cells)

    return danger_zones


def is_ai_in_danger(state):
    """Check whether the AI is currently inside an active bomb's blast area."""

    danger_zones = get_danger_zones(state)

    return state.ai.position in danger_zones


def _get_explosion_times(state):
    """
    Map every blast cell to the remaining time of bombs
    that will affect it.
    """

    explosion_times = {}

    for bomb in state.bombs:

        if bomb.exploded:
            continue

        remaining = max(0.0, float(bomb.remaining_time()))

        affected_cells = bomb.get_explosion_cells(state.board)

        for cell in affected_cells:

            if cell not in explosion_times:
                explosion_times[cell] = []

            explosion_times[cell].append(remaining)

    return explosion_times


def find_escape_path(state, seconds_per_move=0.45):
    """
    Find a time-aware BFS path to a safe cell.

    Unlike ordinary BFS danger avoidance, this allows the AI
    to cross a future blast cell if it can leave before detonation.
    """

    start = state.ai.position

    explosion_times = _get_explosion_times(state)

    if start not in explosion_times:
        return [start]

    if seconds_per_move <= 0:
        return []

    queue = deque([
        (start, [start], 0)
    ])

    visited = {start}

    # Do not walk through other active bombs.
    bomb_positions = {
        bomb.position
        for bomb in state.bombs
        if not bomb.exploded and bomb.position != start
    }

    epsilon = 0.001

    while queue:

        current, path, steps = queue.popleft()

        elapsed_time = steps * seconds_per_move
        next_arrival_time = (steps + 1) * seconds_per_move

        # The AI must leave its current cell before it explodes.
        current_explosions = explosion_times.get(current, [])

        if any(
            elapsed_time - epsilon <= explosion_time
            <= next_arrival_time + epsilon
            for explosion_time in current_explosions
        ):
            continue

        row, col = current

        for dr, dc in DIRECTIONS.values():

            neighbor = (row + dr, col + dc)

            if neighbor in visited:
                continue

            if neighbor in bomb_positions:
                continue

            if not is_walkable(neighbor, state.board):
                continue

            next_steps = steps + 1

            arrival_time = next_steps * seconds_per_move
            departure_time = arrival_time + seconds_per_move

            neighbor_explosions = explosion_times.get(neighbor, [])

            # Ignore explosions that will already have happened
            # before the AI reaches this cell.
            future_explosions = [
                explosion_time
                for explosion_time in neighbor_explosions
                if explosion_time >= arrival_time - epsilon
            ]

            # This cell will be safe when the AI reaches it.
            if not future_explosions:

                return path + [neighbor]

            # The AI cannot stay in this cell if it will explode
            # before the next movement decision.
            unsafe_while_occupying = any(
                arrival_time - epsilon
                <= explosion_time
                <= departure_time + epsilon
                for explosion_time in future_explosions
            )

            if unsafe_while_occupying:
                continue

            visited.add(neighbor)

            queue.append((
                neighbor,
                path + [neighbor],
                next_steps
            ))

    return []


def find_nearest_safe_place(state):
    """Return the nearest safe destination for the AI."""

    path = find_escape_path(state)

    if not path:
        return None

    return path[-1]


def can_escape(state, seconds_per_move=0.45):
    """Check whether the AI can reach a safe cell before detonation."""

    if not is_ai_in_danger(state):
        return True

    path = find_escape_path(
        state,
        seconds_per_move=seconds_per_move
    )

    return bool(path and len(path) > 1)
