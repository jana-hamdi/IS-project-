# AI Algorithms – Minimax & Alpha-Beta Pruning (Member 5)

## Overview
`src/ai/minimax.py` implements the advanced decision-making engine for the **SUPER HARD** AI opponent using **Minimax** with **Alpha-Beta Pruning**.

All coordinates follow the repository convention of `(row, column)`.

---

## Decision Priorities & Evaluation (`evaluate_state`)
`evaluate_state()` scores game states from the AI's perspective using the following strict priority hierarchy:

1. **Survival & Terminal Win/Loss** (`±95,000` to `±100,000`):
   - Eliminating the player or reaching `exit_position` yields highest positive scores (preferring earlier wins).
   - Dying (`ai_hearts <= 0`) or allowing the player to reach `exit_position` yields massive negative scores.
2. **Danger Avoidance & Escape Feasibility**:
   - Evaluates active explosions and predicted `+` bomb blast zones (`BOMB_RANGE = 3`, stopped by `STONE`, absorbed by `WOOD`).
   - Uses bounded BFS (`find_escape_distance`) to verify whether the AI can escape before detonation; inescapable traps receive severe penalties so the AI never sacrifices survival just to approach the player.
3. **Hearts Advantage & Opponent Trapping**:
   - Rewards heart advantage (`ai_hearts - player_hearts`) and detects when an opponent is trapped inside a bomb's blast zone.
4. **Obstacle-Aware Progress to Exit & Clearing Wood**:
   - Uses a precomputed weighted Dijkstra cost map (`compute_exit_cost_map`, matching `astar.py` weights: `EMPTY/EXIT = 1`, `WOOD = 7`, `STONE = blocked`) so the AI navigates around barriers and bombs blocking `WOOD` crates when needed.
5. **Safe Attack Pressure**:
   - Rewards placing bombs that threaten or constrain the player when the AI remains safe.

---

## Public Classes & Functions

### Data Classes
- `BombSnapshot(position, owner=None, timer=2.5, blast_range=3, fuse_turns=8)`
- `MinimaxAction(action_type, target_pos, direction=None, decision_category=...)`
  - `action_type`: `"MOVE"`, `"PLACE_BOMB"`, or `"STAY"`
  - `decision_category`: `"MOVE_TO_EXIT"`, `"ESCAPE"`, `"ATTACK"`, `"CLEAR_OBSTACLE"`, or `"WAIT"`
- `MinimaxSearchState(board, ai_pos, player_pos, exit_pos, ai_hearts=1, player_hearts=1, bombs=(), explosions=())`
- `MinimaxResult(score, action, decision, next_position, place_bomb, nodes_explored, depth_reached, used_alpha_beta, elapsed_ms)`

### Main Entry Points
- `choose_best_decision(game_state=None, *, board=None, ai_pos=None, player_pos=None, exit_pos=None, ai_hearts=None, player_hearts=None, bombs=None, explosions=None, depth=3, max_depth=6, use_alpha_beta=True) -> MinimaxResult`
  - Recommended entry point for `src/ai/ai_controller.py`.
  - Accepts either a `GameState` instance (from `src/game_state.py`) or explicit parameters.
  - Supports heterogeneous bomb inputs (`BombSnapshot`, `Bomb` objects with `.position`/`.pos` and `.remaining_time`/`.timer`, dicts, or `(row, col)` tuples).
- `alpha_beta(state, depth=3, alpha=..., beta=..., maximizing=True, exit_cost_map=None) -> MinimaxResult`
- `minimax(state, depth=3, maximizing=True, exit_cost_map=None) -> MinimaxResult`
- `build_search_state(...) -> MinimaxSearchState`
- `evaluate_state(state, depth=0, exit_cost_map=None, root_board=None) -> float`
- `compute_blast_cells(board, origin, blast_range=3) -> set[tuple[int, int]]`
- `get_danger_cells(board, bombs=None, explosions=None) -> set[tuple[int, int]]`
- `find_escape_distance(board, start, danger_cells, blocked=None, max_steps=12) -> tuple[int | None, int]`

---

## Integration Example (for Member 6 – `ai_controller.py`)
```python
from .minimax import choose_best_decision

result = choose_best_decision(game_state, depth=3)
if result.place_bomb:
    # place bomb at game_state.ai.position
    ...
elif result.next_position != game_state.ai.position:
    # move AI toward result.next_position (direction = result.action.direction)
    ...
```

## Dependencies & Assumptions
- Uses `src/settings.py` constants (`EMPTY`, `STONE`, `WOOD`, `EXIT`, `BOMB_RANGE`, `DIRECTIONS`) and `src/ai/astar.py` helpers (`in_bounds`, `manhattan_distance`).
- Does not require Member 2 (`bomb.py`/`combat.py`) or Member 4 (`bfs.py`/`danger.py`) to be merged yet, while remaining compatible with their bomb/explosion objects.
- Uses `DEFAULT_DEPTH_LIMIT = 3` (capped by `MAX_DEPTH_LIMIT = 6`) for fast real-time performance.
