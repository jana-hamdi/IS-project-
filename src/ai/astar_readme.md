# AI Algorithms – A* Pathfinding

## Overview
This folder contains the AI algorithms used in the game.

The A* Pathfinding algorithm is implemented in `astar.py`. Its main purpose is to find the lowest-cost path from the AI's current position to a target position.

## A* Implementation

The algorithm uses:

- **G Cost:** The actual movement cost from the starting position to the current cell.
- **H Cost:** Manhattan Distance, used to estimate the distance to the goal.
- **F Cost:** The total estimated cost, calculated as `F = G + H`.

A priority queue (`heapq`) is used to explore the most promising positions first.

## Movement Rules

The algorithm considers different cell types:

| Cell Type | Movement Cost | Behavior |
|---|---:|---|
| Empty | 1 | Walkable |
| Exit | 1 | Walkable |
| Wood | 7 | Walkable if `allow_wood=True` |
| Stone | Not allowed | Always blocked |

Additional blocked positions can also be passed to the algorithm.

**Note:** A* only calculates the path. It does not destroy wooden crates or handle bombs. These actions are handled by other game components.

## Main Functions

### `manhattan_distance(start, goal)`
Calculates the Manhattan Distance between two positions.

### `get_neighbors(position, board)`
Returns the valid neighboring cells inside the board boundaries.

### `get_movement_cost(board, position)`
Returns the movement cost of entering a specific cell.

### `reconstruct_path(came_from, current)`
Reconstructs the final path from the starting position to the goal.

### `astar(board, start, goal, allow_wood=True, blocked=None)`
Finds the lowest-cost path using the A* algorithm.

**Parameters:**
- `board`: The game grid.
- `start`: Starting position `(row, column)`.
- `goal`: Target position `(row, column)`.
- `allow_wood`: Determines whether wooden crates can be included in the path.
- `blocked`: Optional set of positions that cannot be crossed.

**Return Value:**
- A list of positions from `start` to `goal`, including both.
- An empty list `[]` if no valid path exists or the input is invalid.
- `[start]` if the starting position is already the goal.

## Testing

Unit tests are implemented in:

`tests/test_astar.py`

The tests cover:
- Manhattan Distance calculation.
- Finding a path on an open map.
- Avoiding stone walls.
- Choosing a lower-cost path around wooden crates.
- Blocking wooden crates when required.
- Handling maps with no available path.
- Calculating the correct exit movement cost.
- Avoiding additional blocked positions.

Run the tests from the project root:

```bash
python -m pytest tests/test_astar.py -v
```

**Test Result:** 8 tests passed.

## Integration

The `astar()` function can be imported by the AI Controller to calculate paths toward selected targets.

The AI Controller is responsible for deciding the target and handling the next game actions based on the returned path.