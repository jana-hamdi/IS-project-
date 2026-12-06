"""Map validation: connectivity, fairness, bomb challenge and shared-arena checks.

Coordinates are (row, column). Wood is destructible; stone is permanent.
The bomb-count search is a static planning approximation, not a real-time
simulation of players, fuse timing, chain reactions, or opponent movement.
"""

from collections import deque
import heapq

from .settings import (
    BOARD_ROWS, BOARD_COLS, EMPTY, STONE, WOOD, EXIT, BOMB_RANGE
)


def in_bounds(position, board):
    r, c = position
    return 0 <= r < len(board) and 0 <= c < len(board[0])


def get_neighbors(position, board):
    r, c = position
    candidates = ((r - 1, c), (r + 1, c), (r, c - 1), (r, c + 1))
    return [p for p in candidates if in_bounds(p, board) and board[p[0]][p[1]] != STONE]


def bfs_path(start, goal, board):
    """Return a potential route, treating destructible wood as passable."""
    if not in_bounds(start, board) or not in_bounds(goal, board):
        return None
    if board[start[0]][start[1]] == STONE or board[goal[0]][goal[1]] == STONE:
        return None
    queue = deque([start])
    parents = {start: None}
    while queue:
        cur = queue.popleft()
        if cur == goal:
            path = []
            while cur is not None:
                path.append(cur)
                cur = parents[cur]
            return list(reversed(path))
        for nxt in get_neighbors(cur, board):
            if nxt not in parents:
                parents[nxt] = cur
                queue.append(nxt)
    return None


def calculate_path_cost(start, goal, board):
    """Weighted Dijkstra estimate: empty/exit=1, wood=7, stone=blocked."""
    if not in_bounds(start, board) or not in_bounds(goal, board):
        return None
    distances = {start: 0}
    frontier = [(0, start)]
    while frontier:
        cost, cur = heapq.heappop(frontier)
        if cost != distances[cur]:
            continue
        if cur == goal:
            return cost
        for nxt in get_neighbors(cur, board):
            tile = board[nxt[0]][nxt[1]]
            step = 7 if tile == WOOD else 1
            new_cost = cost + step
            if new_cost < distances.get(nxt, float("inf")):
                distances[nxt] = new_cost
                heapq.heappush(frontier, (new_cost, nxt))
    return None


def _reachable_cells(start, board, destroyed_wood):
    """Reachable floor cells after the listed wood boxes have been destroyed."""
    if not in_bounds(start, board) or board[start[0]][start[1]] == STONE:
        return set()
    queue = deque([start])
    reached = {start}
    while queue:
        r, c = queue.popleft()
        for nxt in ((r-1,c), (r+1,c), (r,c-1), (r,c+1)):
            if not in_bounds(nxt, board) or nxt in reached:
                continue
            tile = board[nxt[0]][nxt[1]]
            if tile == STONE or (tile == WOOD and nxt not in destroyed_wood):
                continue
            reached.add(nxt)
            queue.append(nxt)
    return reached


def _blast_from(position, board, destroyed_wood, blast_range):
    """Return blast cells and newly destroyed wood using prototype (+) rules."""
    blast = {position}
    newly_destroyed = set()
    r, c = position
    for dr, dc in ((-1,0), (1,0), (0,-1), (0,1)):
        for distance in range(1, blast_range + 1):
            cell = (r + dr * distance, c + dc * distance)
            if not in_bounds(cell, board):
                break
            tile = board[cell[0]][cell[1]]
            if tile == STONE:
                break
            blast.add(cell)
            if tile == WOOD and cell not in destroyed_wood:
                newly_destroyed.add(cell)
                break  # Wood absorbs the blast even when destroyed.
    return blast, newly_destroyed


def _escape_cells(bomb_position, reachable, blast):
    """A legal bomb placement must leave at least one reachable safe tile."""
    return {cell for cell in reachable if cell != bomb_position and cell not in blast}


def minimum_bomb_count(start, goal, board, blast_range=BOMB_RANGE,
                       max_bombs=5, max_states=18000):
    """Bounded map-planning estimate of safe detonations required.

    The search tracks destroyed wood configurations and checks that a safe
    escape tile exists for each detonation. It is a layout validator, not a
    frame-accurate simulation of the player's position, fuse timing, or combat.
    """
    if not in_bounds(start, board) or not in_bounds(goal, board):
        return None
    if board[start[0]][start[1]] == STONE or board[goal[0]][goal[1]] == STONE:
        return None

    initial = frozenset()
    queue = deque([(initial, 0)])
    visited = {initial}
    examined = 0

    while queue:
        destroyed, depth = queue.popleft()
        reachable = _reachable_cells(start, board, destroyed)
        if goal in reachable:
            return depth
        if depth >= max_bombs:
            continue

        next_states = set()
        for bomb_position in reachable:
            blast, newly_destroyed = _blast_from(
                bomb_position, board, destroyed, blast_range
            )
            if not newly_destroyed:
                continue
            if not any(cell not in blast for cell in reachable):
                continue
            next_destroyed = frozenset(set(destroyed) | newly_destroyed)
            if next_destroyed not in visited:
                next_states.add(next_destroyed)

        for state in next_states:
            visited.add(state)
            queue.append((state, depth + 1))
            examined += 1
            if examined >= max_states:
                return None
    return None


def _potential_shared_arena(player_start, ai_start, board):
    """Measure shared navigable topology with wood treated as destructible.

    This intentionally ignores wood as a permanent wall, but never ignores stone.
    It detects maps split by permanent walls rather than temporary wooden crates.
    """
    p_reach = set(_reachable_cells(player_start, board, frozenset(
        (r, c) for r, row in enumerate(board) for c, tile in enumerate(row)
        if tile == WOOD
    )))
    a_reach = set(_reachable_cells(ai_start, board, frozenset(
        (r, c) for r, row in enumerate(board) for c, tile in enumerate(row)
        if tile == WOOD
    )))
    shared = p_reach & a_reach
    return shared, p_reach, a_reach


def _potential_attack_lanes(shared, board, blast_range):
    """Count clear row/column pairs in shared space that could create bomb threats."""
    lanes = set()
    for r, c in shared:
        for dr, dc in ((1,0), (0,1)):
            for distance in range(1, blast_range + 1):
                other = (r + dr * distance, c + dc * distance)
                if not in_bounds(other, board):
                    break
                tile = board[other[0]][other[1]]
                if tile == STONE or tile == WOOD:
                    break
                if other in shared:
                    lanes.add(tuple(sorted(((r,c), other))))
    return len(lanes)


def validate_map(board, player_start, ai_start, exit_position,
                 min_bombs=2, max_bombs=None,
                 max_cost_difference=7, blast_range=BOMB_RANGE,
                 min_shared_cells=12, min_attack_lanes=2):
    """Validate board shape, reachability, bomb challenge, fairness and arena openness."""
    reasons = []
    if not isinstance(board, list) or len(board) != BOARD_ROWS:
        return {"valid": False, "reasons": ["Board must have 11 rows."]}
    if any(not isinstance(row, list) or len(row) != BOARD_COLS for row in board):
        return {"valid": False, "reasons": ["Every board row must have 11 columns."]}

    for name, pos in (("player_start", player_start), ("ai_start", ai_start),
                      ("exit_position", exit_position)):
        if not in_bounds(pos, board):
            reasons.append(f"{name} is outside the board.")
        elif board[pos[0]][pos[1]] == STONE:
            reasons.append(f"{name} is inside a stone wall.")
    if reasons:
        return {"valid": False, "reasons": reasons}

    if player_start == ai_start:
        reasons.append("Player and AI cannot start in the same cell.")
    if board[exit_position[0]][exit_position[1]] != EXIT:
        reasons.append("The EXIT tile is missing.")
    if board[player_start[0]][player_start[1]] == WOOD:
        reasons.append("Player start cannot contain wood.")
    if board[ai_start[0]][ai_start[1]] == WOOD:
        reasons.append("AI start cannot contain wood.")
    if reasons:
        return {"valid": False, "reasons": reasons}

    player_path = bfs_path(player_start, exit_position, board)
    ai_path = bfs_path(ai_start, exit_position, board)
    if player_path is None:
        reasons.append("Player has no possible route to EXIT, even after clearing wood.")
    if ai_path is None:
        reasons.append("AI has no possible route to EXIT, even after clearing wood.")

    player_cost = calculate_path_cost(player_start, exit_position, board)
    ai_cost = calculate_path_cost(ai_start, exit_position, board)
    fairness_difference = (abs(player_cost - ai_cost)
                           if player_cost is not None and ai_cost is not None else None)
    if fairness_difference is not None and fairness_difference > max_cost_difference:
        reasons.append("Player and AI route costs are too different.")

    limit = max_bombs if max_bombs is not None else min_bombs + 2
    player_bombs = minimum_bomb_count(player_start, exit_position, board,
                                      blast_range, limit)
    ai_bombs = minimum_bomb_count(ai_start, exit_position, board,
                                  blast_range, limit)
    if player_bombs is None or player_bombs < min_bombs:
        reasons.append(f"Player needs at least {min_bombs} safe detonations to reach EXIT.")
    if ai_bombs is None or ai_bombs < min_bombs:
        reasons.append(f"AI needs at least {min_bombs} safe detonations to reach EXIT.")

    shared, p_reach, a_reach = _potential_shared_arena(player_start, ai_start, board)
    if len(shared) < min_shared_cells:
        reasons.append("The map does not have enough shared arena space.")
    attack_lanes = _potential_attack_lanes(shared, board, blast_range)
    if attack_lanes < min_attack_lanes:
        reasons.append("The map has too few potential shared bomb-threat lanes.")

    return {
        "valid": not reasons,
        "player_path": player_path,
        "ai_path": ai_path,
        "player_cost": player_cost,
        "ai_cost": ai_cost,
        "fairness_difference": fairness_difference,
        "player_min_bombs": player_bombs,
        "ai_min_bombs": ai_bombs,
        "required_min_bombs": min_bombs,
        "allowed_max_bombs": limit,
        "shared_arena_cells": len(shared),
        "potential_attack_lanes": attack_lanes,
        "reasons": reasons,
    }
