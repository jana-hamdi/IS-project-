"""Minimax and Alpha-Beta Pruning decision engine for SUPER HARD AI.

Coordinates follow the repository convention of (row, column).
"""

from collections import deque
from dataclasses import dataclass, replace
import heapq
import time

from ..settings import (
    BOMB_RANGE,
    DIRECTIONS,
    EMPTY,
    EXIT,
    STONE,
    WOOD,
)
from .astar import in_bounds, manhattan_distance

DEFAULT_DEPTH_LIMIT = 3
MAX_DEPTH_LIMIT = 6
DEFAULT_BOMB_TIMER = 2.5
DEFAULT_FUSE_TURNS = 8
MIN_SCORE = -1_000_000_000.0
MAX_SCORE = 1_000_000_000.0

# Decision categories
DECISION_MOVE_TO_EXIT = "MOVE_TO_EXIT"
DECISION_ESCAPE = "ESCAPE"
DECISION_ATTACK = "ATTACK"
DECISION_CLEAR_OBSTACLE = "CLEAR_OBSTACLE"
DECISION_WAIT = "WAIT"

# Low-level actions simulated in the search tree
ACTION_MOVE = "MOVE"
ACTION_PLACE_BOMB = "PLACE_BOMB"
ACTION_STAY = "STAY"

# Deterministic direction order shared by Minimax and Alpha-Beta
DIRECTION_ORDER = ("UP", "DOWN", "LEFT", "RIGHT")

# Weighted movement costs aligned with astar.py
WOOD_STEP_COST = 7
EMPTY_STEP_COST = 1


@dataclass(frozen=True)
class BombSnapshot:
    """Immutable bomb state used inside Minimax simulation."""

    position: tuple[int, int]
    owner: str | None = None
    timer: float = DEFAULT_BOMB_TIMER
    blast_range: int = BOMB_RANGE
    fuse_turns: int = DEFAULT_FUSE_TURNS


@dataclass(frozen=True)
class MinimaxAction:
    """A candidate action in the game tree."""

    action_type: str
    target_pos: tuple[int, int]
    direction: str | None = None
    decision_category: str = DECISION_MOVE_TO_EXIT


@dataclass(frozen=True)
class MinimaxSearchState:
    """Lightweight immutable state snapshot for Minimax search."""

    board: tuple[tuple[int, ...], ...]
    ai_pos: tuple[int, int]
    player_pos: tuple[int, int]
    exit_pos: tuple[int, int]
    ai_hearts: int = 1
    player_hearts: int = 1
    bombs: tuple[BombSnapshot, ...] = ()
    explosions: frozenset[tuple[int, int]] = frozenset()


@dataclass(frozen=True)
class MinimaxResult:
    """Result returned by Minimax / Alpha-Beta search."""

    score: float
    action: MinimaxAction | None
    decision: str
    next_position: tuple[int, int]
    place_bomb: bool
    nodes_explored: int
    depth_reached: int
    used_alpha_beta: bool
    elapsed_ms: float = 0.0


def _timer_to_fuse_turns(timer: float | None) -> int:
    """Convert remaining bomb timer (seconds) into discrete search plies."""
    if timer is None:
        return DEFAULT_FUSE_TURNS
    if timer <= 0.0:
        return 0
    if timer <= 0.45:
        return 1
    if timer <= 0.85:
        return 2
    if timer <= 1.25:
        return 4
    if timer <= 1.9:
        return 6
    return DEFAULT_FUSE_TURNS


def _normalize_owner(owner) -> str | None:
    if owner is None:
        return None
    if isinstance(owner, str):
        return owner
    return getattr(owner, "name", str(owner))


def normalize_bombs(bombs) -> tuple[BombSnapshot, ...]:
    """Convert heterogeneous bomb objects/dicts/tuples into BombSnapshots."""
    if not bombs:
        return ()

    snapshots = []
    for bomb in bombs:
        if isinstance(bomb, BombSnapshot):
            snapshots.append(bomb)
            continue

        if isinstance(bomb, tuple) and len(bomb) == 2:
            snapshots.append(BombSnapshot(position=bomb))
            continue

        if isinstance(bomb, dict):
            pos = bomb.get("position") or bomb.get("pos")
            timer = bomb.get("remaining_time", bomb.get("timer", DEFAULT_BOMB_TIMER))
            blast_range = bomb.get("blast_range", bomb.get("range", BOMB_RANGE))
            owner = _normalize_owner(bomb.get("owner"))
            fuse = bomb.get("fuse_turns")
            if fuse is None:
                fuse = _timer_to_fuse_turns(timer)
            snapshots.append(
                BombSnapshot(
                    position=tuple(pos),
                    owner=owner,
                    timer=float(timer),
                    blast_range=int(blast_range),
                    fuse_turns=int(fuse),
                )
            )
            continue

        pos = getattr(bomb, "position", None) or getattr(bomb, "pos", None)
        if pos is None:
            continue
        timer = getattr(
            bomb,
            "remaining_time",
            getattr(bomb, "timer", DEFAULT_BOMB_TIMER),
        )
        blast_range = getattr(
            bomb,
            "blast_range",
            getattr(bomb, "range", BOMB_RANGE),
        )
        owner = _normalize_owner(getattr(bomb, "owner", None))
        fuse = getattr(bomb, "fuse_turns", None)
        if fuse is None:
            fuse = _timer_to_fuse_turns(timer)
        snapshots.append(
            BombSnapshot(
                position=tuple(pos),
                owner=owner,
                timer=float(timer),
                blast_range=int(blast_range),
                fuse_turns=int(fuse),
            )
        )

    return tuple(snapshots)


def normalize_explosions(explosions) -> frozenset[tuple[int, int]]:
    """Extract active explosion cell coordinates from any explosion collection."""
    if not explosions:
        return frozenset()

    cells: set[tuple[int, int]] = set()
    for item in explosions:
        if (
            isinstance(item, (tuple, list))
            and len(item) == 2
            and isinstance(item[0], int)
            and isinstance(item[1], int)
        ):
            cells.add((item[0], item[1]))
        elif hasattr(item, "cells"):
            cells.update(tuple(c) for c in item.cells)
        elif isinstance(item, dict) and "cells" in item:
            cells.update(tuple(c) for c in item["cells"])
        elif isinstance(item, (set, frozenset, list, tuple)):
            for c in item:
                cells.add((int(c[0]), int(c[1])))
    return frozenset(cells)


def normalize_board(board) -> tuple[tuple[int, ...], ...]:
    """Convert a 2D list board to an immutable tuple-of-tuples."""
    return tuple(tuple(row) for row in board)


def compute_blast_cells(
    board,
    origin: tuple[int, int],
    blast_range: int = BOMB_RANGE,
) -> set[tuple[int, int]]:
    """Compute (+) blast cells from origin, stopping at Stone and absorbing at Wood."""
    if not board or not in_bounds(origin, board):
        return set()

    cells = {origin}
    row, col = origin
    for direction in DIRECTION_ORDER:
        dr, dc = DIRECTIONS[direction]
        for step in range(1, blast_range + 1):
            nxt = (row + dr * step, col + dc * step)
            if not in_bounds(nxt, board):
                break
            tile = board[nxt[0]][nxt[1]]
            if tile == STONE:
                break
            cells.add(nxt)
            if tile == WOOD:
                break
    return cells


def get_danger_cells(
    board,
    bombs=None,
    explosions=None,
) -> set[tuple[int, int]]:
    """Return all cells covered by active explosions or active bomb blast zones."""
    danger = set(normalize_explosions(explosions))
    for bomb in normalize_bombs(bombs):
        danger.update(compute_blast_cells(board, bomb.position, bomb.blast_range))
    return danger


def find_escape_distance(
    board,
    start: tuple[int, int],
    danger_cells: set[tuple[int, int]] | frozenset[tuple[int, int]],
    blocked: set[tuple[int, int]] | frozenset[tuple[int, int]] | None = None,
    max_steps: int = 12,
) -> tuple[int | None, int]:
    """Use bounded BFS to find nearest safe cell distance and safe reachable count.

    Predicted bomb blast cells can be crossed while fleeing before detonation,
    but the destination itself must lie outside `danger_cells` and `blocked`.
    """
    if not board or not in_bounds(start, board):
        return None, 0

    blocked = blocked or set()
    queue = deque([(start, 0)])
    visited = {start}
    nearest_safe: int | None = None
    safe_count = 0

    while queue:
        pos, dist = queue.popleft()

        if pos not in danger_cells and pos not in blocked:
            if pos != start or start not in danger_cells:
                safe_count += 1
                if nearest_safe is None:
                    nearest_safe = dist

        if dist >= max_steps:
            continue

        row, col = pos
        for direction in DIRECTION_ORDER:
            dr, dc = DIRECTIONS[direction]
            nxt = (row + dr, col + dc)
            if nxt in visited or not in_bounds(nxt, board):
                continue
            if nxt in blocked:
                continue
            tile = board[nxt[0]][nxt[1]]
            if tile not in (EMPTY, EXIT):
                continue
            visited.add(nxt)
            queue.append((nxt, dist + 1))

    return nearest_safe, safe_count


def compute_exit_cost_map(
    board,
    exit_pos: tuple[int, int],
) -> dict[tuple[int, int], int]:
    """Precompute weighted shortest-path cost from every cell to exit_pos.

    Matches A* weights: EMPTY/EXIT = 1, WOOD = 7, STONE = blocked.
    """
    if not board or not in_bounds(exit_pos, board):
        return {}
    if board[exit_pos[0]][exit_pos[1]] == STONE:
        return {}

    distances: dict[tuple[int, int], int] = {exit_pos: 0}
    frontier: list[tuple[int, tuple[int, int]]] = [(0, exit_pos)]

    while frontier:
        cost, pos = heapq.heappop(frontier)
        if cost != distances[pos]:
            continue

        # Cost to enter `pos` when moving toward `exit_pos` from `nxt`
        pos_tile = board[pos[0]][pos[1]]
        step_cost = WOOD_STEP_COST if pos_tile == WOOD else EMPTY_STEP_COST

        row, col = pos
        for direction in DIRECTION_ORDER:
            dr, dc = DIRECTIONS[direction]
            nxt = (row + dr, col + dc)
            if not in_bounds(nxt, board):
                continue
            if board[nxt[0]][nxt[1]] == STONE:
                continue
            new_cost = cost + step_cost
            if new_cost < distances.get(nxt, 1_000_000):
                distances[nxt] = new_cost
                heapq.heappush(frontier, (new_cost, nxt))

    return distances


def _exit_distance(
    state: MinimaxSearchState,
    pos: tuple[int, int],
    exit_cost_map: dict[tuple[int, int], int] | None,
    root_board: tuple[tuple[int, ...], ...] | None,
) -> int:
    """Return obstacle-aware cost to exit when valid, falling back gracefully."""
    if exit_cost_map is not None and root_board is state.board and pos in exit_cost_map:
        return exit_cost_map[pos]
    return manhattan_distance(pos, state.exit_pos)


def _is_walkable_tile(board, pos: tuple[int, int]) -> bool:
    if not in_bounds(pos, board):
        return False
    return board[pos[0]][pos[1]] in (EMPTY, EXIT)


def _has_active_bomb_for_owner(
    bombs: tuple[BombSnapshot, ...],
    owner: str,
) -> bool:
    return any(b.owner == owner for b in bombs)


def _min_fuse_hitting(
    board,
    pos: tuple[int, int],
    bombs: tuple[BombSnapshot, ...],
) -> int | None:
    """Return smallest remaining fuse_turns among bombs whose blast covers pos."""
    min_fuse: int | None = None
    for bomb in bombs:
        if pos in compute_blast_cells(board, bomb.position, bomb.blast_range):
            if min_fuse is None or bomb.fuse_turns < min_fuse:
                min_fuse = bomb.fuse_turns
    return min_fuse


def _is_terminal(state: MinimaxSearchState) -> bool:
    return (
        state.ai_hearts <= 0
        or state.player_hearts <= 0
        or state.ai_pos == state.exit_pos
        or state.player_pos == state.exit_pos
    )


def evaluate_state(
    state: MinimaxSearchState,
    depth: int = 0,
    exit_cost_map: dict[tuple[int, int], int] | None = None,
    root_board: tuple[tuple[int, ...], ...] | None = None,
) -> float:
    """Evaluate a game state from the AI's perspective.

    Priority hierarchy:
    1. Survival & Win/Loss terminal states (alive + reaching exit / eliminating player).
    2. Danger avoidance & escape feasibility (never accept trapped doom for attack).
    3. Remaining hearts advantage & trapping opponent in unavoidable blast.
    4. Obstacle-aware progress toward Exit & clearing blocking Wood crates.
    5. Safe tactical attack pressure against the opponent.
    """
    # 1. Terminal outcomes (earlier wins are better; earlier losses are worse)
    if state.ai_hearts <= 0:
        return -100_000.0 - depth * 10.0
    if state.player_hearts <= 0:
        return 100_000.0 + depth * 10.0
    if state.ai_pos == state.exit_pos:
        return 95_000.0 + depth * 10.0
    if state.player_pos == state.exit_pos:
        return -95_000.0 - depth * 10.0

    board = state.board
    bombs = state.bombs
    bomb_positions = {b.position for b in bombs}
    active_explosions = state.explosions

    bomb_danger: set[tuple[int, int]] = set()
    for bomb in bombs:
        bomb_danger.update(compute_blast_cells(board, bomb.position, bomb.blast_range))
    all_danger = bomb_danger | active_explosions

    score = 0.0

    # 2. Hearts advantage (highest non-terminal strategic advantage)
    score += (state.ai_hearts - state.player_hearts) * 3_500.0

    # 3. AI safety & escape feasibility
    ai_blocked = bomb_positions | active_explosions | {state.player_pos}
    ai_escape_dist, ai_safe_cells = find_escape_distance(
        board,
        state.ai_pos,
        all_danger,
        blocked=ai_blocked,
        max_steps=8,
    )

    ai_in_active_explosion = state.ai_pos in active_explosions
    ai_in_bomb_danger = state.ai_pos in bomb_danger

    if ai_in_active_explosion:
        score -= 40_000.0 if state.ai_hearts == 1 else 8_000.0
    elif ai_in_bomb_danger:
        min_fuse = _min_fuse_hitting(board, state.ai_pos, bombs) or DEFAULT_FUSE_TURNS
        ai_turns_left = (min_fuse + 1) // 2
        if ai_escape_dist is None or ai_escape_dist > ai_turns_left:
            # Trapped in blast zone with no timely escape
            score -= 30_000.0 if state.ai_hearts == 1 else 6_000.0
        elif ai_turns_left <= 1 or ai_escape_dist == ai_turns_left:
            # Imminent detonation: escaping immediately is critical
            score -= 900.0 * ai_escape_dist
        else:
            # Bomb with clean escape margin: mild caution so escape completes
            score -= 80.0 * ai_escape_dist
    elif ai_safe_cells == 0:
        # Currently safe cell, but boxed in with no safe movement options
        score -= 1_200.0
    else:
        score += min(ai_safe_cells, 6) * 12.0

    ai_is_viable = not ai_in_active_explosion and (
        not ai_in_bomb_danger or ai_escape_dist is not None
    )

    # 4. Opponent danger & attack evaluation (only valued when AI stays viable)
    player_blocked = bomb_positions | active_explosions | {state.ai_pos}
    player_escape_dist, player_safe_cells = find_escape_distance(
        board,
        state.player_pos,
        all_danger,
        blocked=player_blocked,
        max_steps=8,
    )

    if ai_is_viable:
        if state.player_pos in active_explosions:
            score += 20_000.0 if state.player_hearts == 1 else 4_000.0
        elif state.player_pos in bomb_danger:
            p_fuse = _min_fuse_hitting(board, state.player_pos, bombs) or DEFAULT_FUSE_TURNS
            p_turns_left = (p_fuse + 1) // 2
            if player_escape_dist is None or player_escape_dist > p_turns_left:
                score += 8_000.0 if state.player_hearts == 1 else 2_500.0
            else:
                score += 450.0 if state.player_hearts == 1 else 260.0
        elif player_safe_cells <= 1 and any(
            manhattan_distance(b.position, state.player_pos) <= b.blast_range + 1
            for b in bombs
        ):
            score += 180.0

    # 5. Progress toward Exit (obstacle-aware distance)
    ai_exit_cost = _exit_distance(state, state.ai_pos, exit_cost_map, root_board)
    player_exit_cost = _exit_distance(state, state.player_pos, exit_cost_map, root_board)

    score -= ai_exit_cost * 25.0
    score += (player_exit_cost - ai_exit_cost) * 14.0

    # 6. Bomb tactical utility: clearing blocking wood & pressuring opponent
    if ai_is_viable:
        for bomb in bombs:
            if bomb.owner not in ("AI", None):
                continue
            blast = compute_blast_cells(board, bomb.position, bomb.blast_range)
            wood_hits = sum(1 for r, c in blast if board[r][c] == WOOD)
            if wood_hits > 0:
                # Extra reward if the bomb targets wood near the exit or along AI's route
                near_exit_wood = any(
                    board[r][c] == WOOD
                    and manhattan_distance((r, c), state.exit_pos) <= ai_exit_cost + 2
                    for r, c in blast
                )
                score += wood_hits * 45.0 + (160.0 if near_exit_wood else 0.0)

            dist_to_player = manhattan_distance(bomb.position, state.player_pos)
            if dist_to_player <= bomb.blast_range + 1:
                score += 95.0 if state.player_hearts == 1 else 55.0

    return score


def get_legal_actions(
    state: MinimaxSearchState,
    is_ai_turn: bool = True,
    allow_suicidal_bomb: bool = False,
) -> list[MinimaxAction]:
    """Generate deterministic, ordered legal actions for the active agent."""
    actor_pos = state.ai_pos if is_ai_turn else state.player_pos
    other_pos = state.player_pos if is_ai_turn else state.ai_pos
    owner_name = "AI" if is_ai_turn else "Player"

    board = state.board
    bomb_positions = {b.position for b in state.bombs}
    active_explosions = state.explosions
    all_danger = get_danger_cells(board, state.bombs, active_explosions)

    actions: list[MinimaxAction] = []
    row, col = actor_pos

    # 1. Movement actions in deterministic order
    for direction in DIRECTION_ORDER:
        dr, dc = DIRECTIONS[direction]
        nxt = (row + dr, col + dc)
        if not _is_walkable_tile(board, nxt):
            continue
        if nxt == other_pos or nxt in bomb_positions:
            continue
        # Never step directly into an active explosion if avoidable
        if nxt in active_explosions:
            continue

        if actor_pos in all_danger and nxt not in all_danger:
            category = DECISION_ESCAPE
        else:
            category = DECISION_MOVE_TO_EXIT

        actions.append(
            MinimaxAction(
                action_type=ACTION_MOVE,
                target_pos=nxt,
                direction=direction,
                decision_category=category,
            )
        )

    # Fallback if every open neighbor had an active explosion
    if not actions:
        for direction in DIRECTION_ORDER:
            dr, dc = DIRECTIONS[direction]
            nxt = (row + dr, col + dc)
            if _is_walkable_tile(board, nxt) and nxt != other_pos and nxt not in bomb_positions:
                actions.append(
                    MinimaxAction(
                        action_type=ACTION_MOVE,
                        target_pos=nxt,
                        direction=direction,
                        decision_category=DECISION_MOVE_TO_EXIT,
                    )
                )

    # 2. Bomb placement action (only if cell has no bomb and owner doesn't already hold one)
    if (
        actor_pos not in bomb_positions
        and actor_pos not in active_explosions
        and not _has_active_bomb_for_owner(state.bombs, owner_name)
    ):
        new_bomb = BombSnapshot(
            position=actor_pos,
            owner=owner_name,
            timer=DEFAULT_BOMB_TIMER,
            blast_range=BOMB_RANGE,
            fuse_turns=DEFAULT_FUSE_TURNS,
        )
        new_blast = compute_blast_cells(board, actor_pos, BOMB_RANGE)
        hits_opponent = other_pos in new_blast
        hits_wood = any(board[r][c] == WOOD for r, c in new_blast)

        if hits_opponent or hits_wood:
            trial_danger = all_danger | new_blast
            trial_blocked = bomb_positions | {actor_pos, other_pos} | active_explosions
            escape_dist, _ = find_escape_distance(
                board,
                actor_pos,
                trial_danger,
                blocked=trial_blocked,
                max_steps=DEFAULT_FUSE_TURNS,
            )
            if allow_suicidal_bomb or (escape_dist is not None and escape_dist < DEFAULT_FUSE_TURNS):
                category = DECISION_ATTACK if hits_opponent else DECISION_CLEAR_OBSTACLE
                actions.append(
                    MinimaxAction(
                        action_type=ACTION_PLACE_BOMB,
                        target_pos=actor_pos,
                        direction=None,
                        decision_category=category,
                    )
                )

    # 3. Stay action (always available as safe wait / last-resort tie-breaker)
    actions.append(
        MinimaxAction(
            action_type=ACTION_STAY,
            target_pos=actor_pos,
            direction=None,
            decision_category=DECISION_WAIT,
        )
    )

    return actions


def _detonate_expired_bombs(
    board: tuple[tuple[int, ...], ...],
    bombs: list[BombSnapshot],
    ai_pos: tuple[int, int],
    player_pos: tuple[int, int],
    ai_hearts: int,
    player_hearts: int,
    existing_explosions: frozenset[tuple[int, int]],
) -> tuple[
    tuple[tuple[int, ...], ...],
    tuple[BombSnapshot, ...],
    int,
    int,
    frozenset[tuple[int, int]],
]:
    """Advance bomb fuses by 1 ply and resolve detonations + chain reactions."""
    ticked = [replace(b, fuse_turns=b.fuse_turns - 1) for b in bombs]
    exploded_cells: set[tuple[int, int]] = set(existing_explosions)
    remaining: list[BombSnapshot] = []
    to_detonate: list[BombSnapshot] = []

    for bomb in ticked:
        if bomb.fuse_turns <= 0:
            to_detonate.append(bomb)
        else:
            remaining.append(bomb)

    if not to_detonate:
        return board, tuple(remaining), ai_hearts, player_hearts, existing_explosions

    mutable_board = [list(row) for row in board]
    processed_positions: set[tuple[int, int]] = set()

    while to_detonate:
        bomb = to_detonate.pop(0)
        if bomb.position in processed_positions:
            continue
        processed_positions.add(bomb.position)

        blast = compute_blast_cells(mutable_board, bomb.position, bomb.blast_range)
        exploded_cells.update(blast)

        for r, c in blast:
            if mutable_board[r][c] == WOOD:
                mutable_board[r][c] = EMPTY

        # Chain reaction with any remaining bombs inside the blast
        next_remaining: list[BombSnapshot] = []
        for other in remaining:
            if other.position in blast:
                to_detonate.append(other)
            else:
                next_remaining.append(other)
        remaining = next_remaining

    if ai_pos in exploded_cells:
        ai_hearts = max(0, ai_hearts - 1)
    if player_pos in exploded_cells:
        player_hearts = max(0, player_hearts - 1)

    new_board = tuple(tuple(row) for row in mutable_board)
    return new_board, tuple(remaining), ai_hearts, player_hearts, frozenset(exploded_cells)


def apply_action(
    state: MinimaxSearchState,
    action: MinimaxAction,
    is_ai_turn: bool = True,
) -> MinimaxSearchState:
    """Return the resulting MinimaxSearchState after applying an action."""
    ai_pos = state.ai_pos
    player_pos = state.player_pos
    bombs = list(state.bombs)
    ai_hearts = state.ai_hearts
    player_hearts = state.player_hearts

    if action.action_type == ACTION_MOVE:
        if is_ai_turn:
            ai_pos = action.target_pos
        else:
            player_pos = action.target_pos
    elif action.action_type == ACTION_PLACE_BOMB:
        owner = "AI" if is_ai_turn else "Player"
        bombs.append(
            BombSnapshot(
                position=action.target_pos,
                owner=owner,
                timer=DEFAULT_BOMB_TIMER,
                blast_range=BOMB_RANGE,
                fuse_turns=DEFAULT_FUSE_TURNS,
            )
        )

    # Existing active explosions damage the acting agent if they stay in or enter them
    if state.explosions:
        if is_ai_turn and ai_pos in state.explosions:
            ai_hearts = max(0, ai_hearts - 1)
        elif not is_ai_turn and player_pos in state.explosions:
            player_hearts = max(0, player_hearts - 1)

    new_board, remaining_bombs, ai_hearts, player_hearts, new_explosions = _detonate_expired_bombs(
        state.board,
        bombs,
        ai_pos,
        player_pos,
        ai_hearts,
        player_hearts,
        frozenset(),  # previous frame's active explosion clears after 1 ply
    )

    return MinimaxSearchState(
        board=new_board,
        ai_pos=ai_pos,
        player_pos=player_pos,
        exit_pos=state.exit_pos,
        ai_hearts=ai_hearts,
        player_hearts=player_hearts,
        bombs=remaining_bombs,
        explosions=new_explosions,
    )


def _classify_root_decision(
    state: MinimaxSearchState,
    action: MinimaxAction | None,
) -> str:
    """Classify the selected root action into a high-level AI decision."""
    if action is None or action.action_type == ACTION_STAY:
        return DECISION_WAIT

    if action.action_type == ACTION_PLACE_BOMB:
        blast = compute_blast_cells(state.board, action.target_pos, BOMB_RANGE)
        if state.player_pos in blast:
            return DECISION_ATTACK
        return DECISION_CLEAR_OBSTACLE

    danger = get_danger_cells(state.board, state.bombs, state.explosions)
    if state.ai_pos in danger and action.target_pos not in danger:
        return DECISION_ESCAPE
    if state.ai_pos in danger:
        # Stepping closer to safety while still fleeing blast
        blocked = {b.position for b in state.bombs} | state.explosions | {state.player_pos}
        curr_escape, _ = find_escape_distance(state.board, state.ai_pos, danger, blocked=blocked)
        next_escape, _ = find_escape_distance(state.board, action.target_pos, danger, blocked=blocked)
        if curr_escape is not None and next_escape is not None and next_escape < curr_escape:
            return DECISION_ESCAPE

    return action.decision_category


def _validate_depth(depth: int) -> None:
    if not isinstance(depth, int) or depth < 0:
        raise ValueError("depth must be a non-negative integer.")


def minimax(
    state: MinimaxSearchState,
    depth: int = DEFAULT_DEPTH_LIMIT,
    maximizing: bool = True,
    exit_cost_map: dict[tuple[int, int], int] | None = None,
) -> MinimaxResult:
    """Run standard Minimax search (without pruning) up to `depth`."""
    _validate_depth(depth)
    start_time = time.perf_counter()
    root_board = state.board
    if exit_cost_map is None:
        exit_cost_map = compute_exit_cost_map(root_board, state.exit_pos)

    nodes = 0

    def _search(
        cur_state: MinimaxSearchState,
        rem_depth: int,
        is_max: bool,
    ) -> tuple[float, MinimaxAction | None]:
        nonlocal nodes
        nodes += 1

        if rem_depth == 0 or _is_terminal(cur_state):
            return evaluate_state(cur_state, rem_depth, exit_cost_map, root_board), None

        actions = get_legal_actions(cur_state, is_ai_turn=is_max)
        if is_max:
            best_val = MIN_SCORE
            best_act: MinimaxAction | None = None
            for act in actions:
                nxt_state = apply_action(cur_state, act, is_ai_turn=True)
                val, _ = _search(nxt_state, rem_depth - 1, False)
                if val > best_val:
                    best_val = val
                    best_act = act
            return best_val, best_act

        best_val = MAX_SCORE
        best_act = None
        for act in actions:
            nxt_state = apply_action(cur_state, act, is_ai_turn=False)
            val, _ = _search(nxt_state, rem_depth - 1, True)
            if val < best_val:
                best_val = val
                best_act = act
        return best_val, best_act

    best_score, best_action = _search(state, depth, maximizing)
    elapsed_ms = (time.perf_counter() - start_time) * 1000.0
    decision = _classify_root_decision(state, best_action)
    next_pos = best_action.target_pos if best_action is not None else state.ai_pos
    place_bomb = best_action is not None and best_action.action_type == ACTION_PLACE_BOMB

    return MinimaxResult(
        score=best_score,
        action=best_action,
        decision=decision,
        next_position=next_pos,
        place_bomb=place_bomb,
        nodes_explored=nodes,
        depth_reached=depth,
        used_alpha_beta=False,
        elapsed_ms=elapsed_ms,
    )


def alpha_beta(
    state: MinimaxSearchState,
    depth: int = DEFAULT_DEPTH_LIMIT,
    alpha: float = MIN_SCORE,
    beta: float = MAX_SCORE,
    maximizing: bool = True,
    exit_cost_map: dict[tuple[int, int], int] | None = None,
) -> MinimaxResult:
    """Run Minimax with Alpha-Beta Pruning up to `depth`."""
    _validate_depth(depth)
    start_time = time.perf_counter()
    root_board = state.board
    if exit_cost_map is None:
        exit_cost_map = compute_exit_cost_map(root_board, state.exit_pos)

    nodes = 0

    def _search(
        cur_state: MinimaxSearchState,
        rem_depth: int,
        cur_alpha: float,
        cur_beta: float,
        is_max: bool,
    ) -> tuple[float, MinimaxAction | None]:
        nonlocal nodes
        nodes += 1

        if rem_depth == 0 or _is_terminal(cur_state):
            return evaluate_state(cur_state, rem_depth, exit_cost_map, root_board), None

        actions = get_legal_actions(cur_state, is_ai_turn=is_max)
        if is_max:
            best_val = MIN_SCORE
            best_act: MinimaxAction | None = None
            for act in actions:
                nxt_state = apply_action(cur_state, act, is_ai_turn=True)
                val, _ = _search(nxt_state, rem_depth - 1, cur_alpha, cur_beta, False)
                if val > best_val:
                    best_val = val
                    best_act = act
                if best_val > cur_alpha:
                    cur_alpha = best_val
                if cur_beta <= cur_alpha:
                    break
            return best_val, best_act

        best_val = MAX_SCORE
        best_act = None
        for act in actions:
            nxt_state = apply_action(cur_state, act, is_ai_turn=False)
            val, _ = _search(nxt_state, rem_depth - 1, cur_alpha, cur_beta, True)
            if val < best_val:
                best_val = val
                best_act = act
            if best_val < cur_beta:
                cur_beta = best_val
            if cur_beta <= cur_alpha:
                break
        return best_val, best_act

    best_score, best_action = _search(state, depth, alpha, beta, maximizing)
    elapsed_ms = (time.perf_counter() - start_time) * 1000.0
    decision = _classify_root_decision(state, best_action)
    next_pos = best_action.target_pos if best_action is not None else state.ai_pos
    place_bomb = best_action is not None and best_action.action_type == ACTION_PLACE_BOMB

    return MinimaxResult(
        score=best_score,
        action=best_action,
        decision=decision,
        next_position=next_pos,
        place_bomb=place_bomb,
        nodes_explored=nodes,
        depth_reached=depth,
        used_alpha_beta=True,
        elapsed_ms=elapsed_ms,
    )


def build_search_state(
    game_state=None,
    *,
    board=None,
    ai_pos=None,
    player_pos=None,
    exit_pos=None,
    ai_hearts: int | None = None,
    player_hearts: int | None = None,
    bombs=None,
    explosions=None,
) -> MinimaxSearchState:
    """Create a MinimaxSearchState from a GameState object or explicit fields."""
    if game_state is not None:
        board = board if board is not None else game_state.board
        ai_pos = ai_pos if ai_pos is not None else game_state.ai.position
        player_pos = player_pos if player_pos is not None else game_state.player.position
        exit_pos = exit_pos if exit_pos is not None else game_state.exit_position
        if ai_hearts is None:
            ai_hearts = game_state.ai.hearts if game_state.ai.alive else 0
        if player_hearts is None:
            player_hearts = game_state.player.hearts if game_state.player.alive else 0
        bombs = bombs if bombs is not None else getattr(game_state, "bombs", ())
        explosions = (
            explosions
            if explosions is not None
            else getattr(game_state, "explosions", ())
        )

    if board is None or ai_pos is None or player_pos is None or exit_pos is None:
        raise ValueError("board, ai_pos, player_pos, and exit_pos are required.")

    return MinimaxSearchState(
        board=normalize_board(board),
        ai_pos=tuple(ai_pos),
        player_pos=tuple(player_pos),
        exit_pos=tuple(exit_pos),
        ai_hearts=1 if ai_hearts is None else int(ai_hearts),
        player_hearts=1 if player_hearts is None else int(player_hearts),
        bombs=normalize_bombs(bombs),
        explosions=normalize_explosions(explosions),
    )


def choose_best_decision(
    game_state=None,
    *,
    board=None,
    ai_pos=None,
    player_pos=None,
    exit_pos=None,
    ai_hearts: int | None = None,
    player_hearts: int | None = None,
    bombs=None,
    explosions=None,
    depth: int = DEFAULT_DEPTH_LIMIT,
    max_depth: int | None = MAX_DEPTH_LIMIT,
    use_alpha_beta: bool = True,
) -> MinimaxResult:
    """High-level entry point for SUPER HARD AI decision making.

    Accepts either a `GameState` instance or explicit board/position parameters.
    Respects `max_depth` cap to keep decision latency bounded.
    """
    _validate_depth(depth)
    effective_depth = min(depth, max_depth) if max_depth is not None else depth

    search_state = build_search_state(
        game_state,
        board=board,
        ai_pos=ai_pos,
        player_pos=player_pos,
        exit_pos=exit_pos,
        ai_hearts=ai_hearts,
        player_hearts=player_hearts,
        bombs=bombs,
        explosions=explosions,
    )

    if use_alpha_beta:
        return alpha_beta(search_state, depth=effective_depth)
    return minimax(search_state, depth=effective_depth)
