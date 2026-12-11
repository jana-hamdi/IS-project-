
"""AI decision controller for Bomb Maze."""

from dataclasses import dataclass, replace

from ..settings import BOMB_RANGE, DIRECTIONS, WOOD, EMPTY, EXIT
from .astar import astar
from .danger import is_ai_in_danger, find_escape_path, get_danger_zones
from .minimax import BombSnapshot, choose_best_decision


@dataclass
class AIAction:
    """Unified action returned by the AI controller."""

    action_type: str
    target_pos: tuple = None
    direction: str = None
    decision: str = None
    details: object = None


def _get_direction(start, end):
    """Convert two adjacent positions into a movement direction."""

    dr = end[0] - start[0]
    dc = end[1] - start[1]

    for direction, (move_dr, move_dc) in DIRECTIONS.items():
        if (dr, dc) == (move_dr, move_dc):
            return direction

    return None


def _move_action(current_pos, next_pos, decision):
    """Create a unified movement action."""

    return AIAction(
        action_type="MOVE",
        target_pos=next_pos,
        direction=_get_direction(current_pos, next_pos),
        decision=decision
    )


def _choose_hard_action(state):
    """Choose an action using A*, BFS, and a persistent AI plan."""

    ai_position = state.ai.position
    player_position = state.player.position
    plan = state.ai_plan

    active_target_bomb = None

    if plan.bomb_position is not None:
        for bomb in state.bombs:
            if not bomb.exploded and bomb.position == plan.bomb_position:
                active_target_bomb = bomb
                break

    if plan.mode == "APPROACH" and active_target_bomb is not None:
        plan.mode = "ESCAPE"

    if plan.mode == "ESCAPE":

        if active_target_bomb is None:
            plan.mode = "APPROACH"
            plan.target_wood = None
            plan.bomb_position = None
            plan.escape_position = None
            plan.waiting_for_bomb = None

        else:
            if is_ai_in_danger(state):
                escape_path = find_escape_path(state)

                if escape_path and len(escape_path) > 1:
                    plan.escape_position = escape_path[-1]
                    return _move_action(
                        ai_position,
                        escape_path[1],
                        "ESCAPE"
                    )

                return AIAction(
                    action_type="WAIT",
                    target_pos=ai_position,
                    decision="NO_SAFE_ESCAPE"
                )

            plan.mode = "WAIT"
            plan.waiting_for_bomb = active_target_bomb

            return AIAction(
                action_type="WAIT",
                target_pos=ai_position,
                decision="WAIT_FOR_EXPLOSION"
            )

    if plan.mode == "WAIT":

        if active_target_bomb is not None:
            return AIAction(
                action_type="WAIT",
                target_pos=ai_position,
                decision="WAIT_FOR_EXPLOSION"
            )

        plan.mode = "APPROACH"
        plan.target_wood = None
        plan.bomb_position = None
        plan.escape_position = None
        plan.waiting_for_bomb = None

    if is_ai_in_danger(state):
        escape_path = find_escape_path(state)

        if escape_path and len(escape_path) > 1:
            return _move_action(
                ai_position,
                escape_path[1],
                "ESCAPE"
            )

        return AIAction(
            action_type="WAIT",
            target_pos=ai_position,
            decision="NO_SAFE_ESCAPE"
        )

    blocked = {player_position} | get_danger_zones(state)

    path = astar(
        state.board,
        ai_position,
        state.exit_position,
        allow_wood=False,
        blocked=blocked
    )

    if path:
        if len(path) > 1:
            return _move_action(
                ai_position,
                path[1],
                "MOVE_TO_EXIT"
            )

        return AIAction(
            action_type="WAIT",
            target_pos=ai_position,
            decision="AT_EXIT"
        )

    planned_path = astar(
        state.board,
        ai_position,
        state.exit_position,
        allow_wood=True,
        blocked=blocked
    )

    if not planned_path:
        return AIAction(
            action_type="WAIT",
            target_pos=ai_position,
            decision="NO_PATH"
        )

    first_wood_index = None
    target_wood = None

    for index, position in enumerate(planned_path[1:], start=1):
        row, col = position

        if state.board[row][col] == WOOD:
            first_wood_index = index
            target_wood = position
            break

    if first_wood_index is None:
        return AIAction(
            action_type="WAIT",
            target_pos=ai_position,
            decision="NO_CLEAR_ROUTE"
        )

    if first_wood_index > 1:
        return _move_action(
            ai_position,
            planned_path[1],
            "CLEAR_OBSTACLE"
        )

    plan.target_wood = target_wood
    plan.bomb_position = ai_position
    plan.escape_position = None
    plan.waiting_for_bomb = None

    return AIAction(
        action_type="PLACE_BOMB",
        target_pos=ai_position,
        decision="CLEAR_OBSTACLE"
    )


def _convert_bombs_for_minimax(bombs):
    """Convert real bombs into Minimax snapshots with accurate fuse time."""

    snapshots = []

    for bomb in bombs:
        if bomb.exploded:
            continue

        timer = getattr(bomb, "remaining_time", 2.5)

        if callable(timer):
            timer = timer()

        timer = max(0.0, float(timer))

        if timer <= 0:
            fuse_turns = 0
        elif timer <= 0.45:
            fuse_turns = 1
        elif timer <= 0.85:
            fuse_turns = 2
        elif timer <= 1.25:
            fuse_turns = 4
        elif timer <= 1.9:
            fuse_turns = 6
        else:
            fuse_turns = 8

        snapshots.append(
            BombSnapshot(
                position=bomb.position,
                owner=getattr(bomb, "owner", None),
                timer=timer,
                blast_range=BOMB_RANGE,
                fuse_turns=fuse_turns
            )
        )

    return snapshots


def _find_loop_alternative(state, ai_position, history):
    """
    Find a safe alternative move that avoids recently visited positions.

    Alternatives are ranked by their A* path length to the exit.
    """

    danger_zones = get_danger_zones(state)
    blocked = {state.player.position} | danger_zones

    alternatives = []

    for direction, (dr, dc) in DIRECTIONS.items():
        candidate = (
            ai_position[0] + dr,
            ai_position[1] + dc
        )

        row, col = candidate

        if not (
            0 <= row < len(state.board)
            and 0 <= col < len(state.board[row])
        ):
            continue

        if candidate in blocked:
            continue

        if state.board[row][col] not in (EMPTY, EXIT):
            continue

        if candidate in history:
            continue

        path = astar(
            state.board,
            candidate,
            state.exit_position,
            allow_wood=True,
            blocked=blocked
        )

        if path:
            alternatives.append(
                (len(path), direction, candidate)
            )

    if not alternatives:
        return None

    alternatives.sort(key=lambda item: item[0])

    _, direction, candidate = alternatives[0]

    return candidate


def _choose_super_hard_action(state):
    """Choose an action using Minimax, Alpha-Beta, and loop detection."""

    ai_position = state.ai.position
    plan = state.ai_plan

    minimax_state = replace(
        state,
        bombs=_convert_bombs_for_minimax(state.bombs)
    )

    result = choose_best_decision(
        minimax_state,
        depth=3,
        use_alpha_beta=True
    )

    if result is None or result.action is None:
        return AIAction(
            action_type="WAIT",
            target_pos=ai_position,
            decision="NO_DECISION"
        )

    if result.place_bomb or result.action.action_type == "PLACE_BOMB":
        return AIAction(
            action_type="PLACE_BOMB",
            target_pos=ai_position,
            decision=result.decision,
            details=result
        )

    if result.action.action_type == "MOVE":

        next_position = result.next_position

        if next_position is None:
            next_position = result.action.target_pos

        if next_position is None:
            return AIAction(
                action_type="WAIT",
                target_pos=ai_position,
                decision=result.decision,
                details=result
            )

        # Keep the latest actual AI positions.
        history = plan.position_history

        if not history or history[-1] != ai_position:
            history.append(ai_position)

        # Keep only the latest 6 positions.
        del history[:-6]

        # A move is suspicious if it returns to a recently visited cell.
        creates_loop = next_position in history

        # Do not interfere with Minimax when escaping danger.
        if creates_loop and not is_ai_in_danger(state):

            alternative = _find_loop_alternative(
                state,
                ai_position,
                history
            )

            if alternative is not None:
                next_position = alternative

        # Preserve the previous two-position tracking.
        plan.previous_ai_position = plan.last_ai_position
        plan.last_ai_position = ai_position

        return AIAction(
            action_type="MOVE",
            target_pos=next_position,
            direction=_get_direction(ai_position, next_position),
            decision=(
                "BREAK_MOVEMENT_LOOP"
                if creates_loop and next_position != result.next_position
                else result.decision
            ),
            details=result
        )

    return AIAction(
        action_type="WAIT",
        target_pos=ai_position,
        decision=result.decision,
        details=result
    )


def choose_ai_action(state):
    """Return an AIAction based on the selected difficulty."""

    if state.game_status != "RUNNING" or not state.ai.alive:
        return AIAction(
            action_type="WAIT",
            target_pos=state.ai.position,
            decision="GAME_NOT_RUNNING"
        )

    if state.difficulty == "HARD":
        return _choose_hard_action(state)

    if state.difficulty == "SUPER_HARD":
        return _choose_super_hard_action(state)

    raise ValueError(
        f"Unsupported difficulty: {state.difficulty}"
    )
