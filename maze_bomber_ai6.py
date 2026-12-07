import pygame
import random
import heapq
from collections import deque

# ============================================================
# MAZE BOMBER AI
# Algorithms: A*, BFS, Minimax, Alpha-Beta Pruning
# ============================================================
pygame.init()

GRID_SIZE = 11
TILE_SIZE = 54
HUD_HEIGHT = 112
WIDTH = GRID_SIZE * TILE_SIZE
HEIGHT = GRID_SIZE * TILE_SIZE + HUD_HEIGHT
FPS = 60
BOMB_TIMER = 2500
EXPLOSION_TIME = 450
MOVE_DELAY = 145
AI_MOVE_DELAY = 300
MATCH_LIMIT = 5 * 60 * 1000
SUDDEN_DEATH_START = 3 * 60 * 1000
SUDDEN_DEATH_INTERVAL = 10 * 1000
MAX_RING = 4
BLAST_RANGE = 3

BLACK = (20, 22, 27)
WHITE = (235, 235, 235)
FLOOR = (205, 208, 211)
GRID_LINE = (165, 169, 173)
STONE_COLOR = (90, 96, 105)
WOOD_COLOR = (145, 91, 48)
EXIT_COLOR = (45, 175, 95)
BLUE = (55, 125, 245)
RED = (225, 65, 65)
YELLOW = (255, 215, 45)
ORANGE = (255, 125, 25)
MUTED = (175, 180, 188)

screen = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption("Maze Bomber AI")
clock = pygame.time.Clock()
font = pygame.font.SysFont("arial", 21, bold=True)
small_font = pygame.font.SysFont("arial", 16)
big_font = pygame.font.SysFont("arial", 32, bold=True)

EMPTY, STONE, WOOD, EXIT = 0, 1, 2, 3
DIRECTIONS = [(1, 0), (-1, 0), (0, 1), (0, -1)]


def in_bounds(x, y):
    return 0 <= x < GRID_SIZE and 0 <= y < GRID_SIZE


def neighbors(pos):
    x, y = pos
    for dx, dy in DIRECTIONS:
        nxt = (x + dx, y + dy)
        if in_bounds(*nxt):
            yield nxt


def manhattan(a, b):
    return abs(a[0] - b[0]) + abs(a[1] - b[1])


def is_open(grid, pos, allow_wood=False):
    x, y = pos
    if not in_bounds(x, y):
        return False
    tile = grid[y][x]
    return tile in (EMPTY, EXIT) or (allow_wood and tile == WOOD)


def bfs_distance(grid, start, goal):
    """Shortest walkable distance; wood is treated as a wall."""
    queue = deque([(start, 0)])
    seen = {start}
    while queue:
        pos, dist = queue.popleft()
        if pos == goal:
            return dist
        for nxt in neighbors(pos):
            if nxt not in seen and is_open(grid, nxt):
                seen.add(nxt)
                queue.append((nxt, dist + 1))
    return 10 ** 6


def choose_fair_exit(grid):
    """Choose a central exit with room for a 3-box wooden ring."""
    candidates = []
    spawn_player = (1, 1)
    spawn_ai = (9, 9)

    for y in range(3, 8):
        for x in range(3, 8):
            pos = (x, y)
            if grid[y][x] == STONE:
                continue

            adjacent = list(neighbors(pos))
            # The exit needs four non-stone neighboring cells so we can
            # place three wooden boxes and leave one deliberate entrance.
            if len(adjacent) != 4 or any(grid[ny][nx] == STONE for nx, ny in adjacent):
                continue

            old = grid[y][x]
            grid[y][x] = EMPTY

            # Measure fairness on the maze before the decorative exit ring
            # is added. Wood is temporarily passable for candidate scoring.
            saved_wood = []
            for row_y in range(1, GRID_SIZE - 1):
                for col_x in range(1, GRID_SIZE - 1):
                    if grid[row_y][col_x] == WOOD:
                        saved_wood.append((col_x, row_y))
                        grid[row_y][col_x] = EMPTY

            dp = bfs_distance(grid, spawn_player, pos)
            da = bfs_distance(grid, spawn_ai, pos)

            for wx, wy in saved_wood:
                grid[wy][wx] = WOOD
            grid[y][x] = old

            if dp < 10 ** 6 and da < 10 ** 6:
                candidates.append((abs(dp - da), dp + da,
                                   manhattan(pos, (5, 5)), pos))

    if not candidates:
        # The standard 11x11 pillar layout always has a suitable central
        # location, but retain a safe fallback for altered map dimensions.
        return (5, 5)

    candidates.sort()
    return candidates[0][3]


def generate_map():
    grid = [[EMPTY for _ in range(GRID_SIZE)] for _ in range(GRID_SIZE)]

    # Solid outer border and indestructible inner pillars.
    for i in range(GRID_SIZE):
        grid[0][i] = grid[GRID_SIZE - 1][i] = STONE
        grid[i][0] = grid[i][GRID_SIZE - 1] = STONE
    for y in range(2, GRID_SIZE - 1, 2):
        for x in range(2, GRID_SIZE - 1, 2):
            grid[y][x] = STONE

    # Keep both spawn zones and their first few escape tiles clear.
    safe_cells = {
        (1, 1), (1, 2), (2, 1), (3, 1), (1, 3),
        (9, 9), (9, 8), (8, 9), (7, 9), (9, 7)
    }

    # Scatter destructible wood throughout the maze.
    for y in range(1, GRID_SIZE - 1):
        for x in range(1, GRID_SIZE - 1):
            if grid[y][x] == EMPTY and (x, y) not in safe_cells:
                if random.random() < 0.24:
                    grid[y][x] = WOOD

    exit_pos = choose_fair_exit(grid)
    ex, ey = exit_pos
    grid[ey][ex] = EXIT

    # IMPORTANT: all four sides of the Exit are protected by destructible
    # wooden boxes. Neither player can simply walk onto the Exit: at least
    # one box must be destroyed with a bomb to create an entrance.
    for x, y in neighbors(exit_pos):
        # Candidate selection guarantees these four cells are not Stone.
        grid[y][x] = WOOD

    return grid, exit_pos


# -------------------- PATHFINDING --------------------
def astar(grid, start, goal, allow_wood=True, blocked=None):
    blocked = blocked or set()
    frontier = [(0, start)]
    came_from = {}
    cost = {start: 0}
    while frontier:
        _, current = heapq.heappop(frontier)
        if current == goal:
            path = []
            while current != start:
                path.append(current)
                current = came_from[current]
            return list(reversed(path))
        for nxt in neighbors(current):
            if nxt in blocked or not is_open(grid, nxt, allow_wood):
                continue
            tile = grid[nxt[1]][nxt[0]]
            step = 7 if tile == WOOD else 1
            new_cost = cost[current] + step
            if nxt not in cost or new_cost < cost[nxt]:
                cost[nxt] = new_cost
                came_from[nxt] = current
                heapq.heappush(frontier, (new_cost + manhattan(nxt, goal), nxt))
    return []


# -------------------- BOMBS AND BLASTS --------------------
class Bomb:
    def __init__(self, pos, owner, now):
        self.pos = pos
        self.owner = owner
        self.place_time = now


class Explosion:
    def __init__(self, cells, now, owner=None):
        self.cells = set(cells)
        self.start_time = now
        self.owner = owner
        self.damaged = set()


def blast_cells(grid, origin):
    result = {origin}
    ox, oy = origin
    for dx, dy in DIRECTIONS:
        for distance in range(1, BLAST_RANGE + 1):
            x, y = ox + dx * distance, oy + dy * distance
            if not in_bounds(x, y):
                break
            tile = grid[y][x]
            if tile == STONE:
                break
            result.add((x, y))
            if tile == WOOD:
                break
    return result


def predicted_danger(grid, bombs, explosions):
    danger = set()
    for bomb in bombs:
        danger |= blast_cells(grid, bomb.pos)
    for exp in explosions:
        danger |= exp.cells
    return danger


def bfs_nearest_safe(grid, start, danger, bombs, extra_blocked=None):
    """Find a shortest path from start to a reachable tile outside danger."""
    bomb_cells = {b.pos for b in bombs}
    blocked = bomb_cells | (extra_blocked or set())
    queue = deque([start])
    came_from = {start: None}
    goal = None
    while queue:
        current = queue.popleft()
        if current != start and current not in danger and current not in blocked:
            goal = current
            break
        for nxt in neighbors(current):
            if nxt in came_from or nxt in blocked or nxt in danger:
                continue
            if is_open(grid, nxt):
                came_from[nxt] = current
                queue.append(nxt)
    if goal is None:
        return []
    path = []
    cur = goal
    while cur != start:
        path.append(cur)
        cur = came_from[cur]
    return list(reversed(path))


# -------------------- PLAYERS --------------------
class Player:
    def __init__(self, x, y, color, label, hearts=3):
        self.pos = (x, y)
        self.color = color
        self.label = label
        self.hearts = hearts
        self.invulnerable_until = 0

    def move_to(self, target, grid, bombs):
        if not is_open(grid, target):
            return False
        if any(b.pos == target for b in bombs):
            return False
        self.pos = target
        return True

    def draw(self):
        x, y = self.pos
        margin = 9
        rect = pygame.Rect(x * TILE_SIZE + margin, y * TILE_SIZE + margin,
                           TILE_SIZE - margin * 2, TILE_SIZE - margin * 2)
        pygame.draw.rect(screen, self.color, rect, border_radius=9)
        pygame.draw.rect(screen, WHITE, rect, 2, border_radius=9)


def place_bomb(owner, bombs, now):
    if any(b.pos == owner.pos for b in bombs):
        return False
    bombs.append(Bomb(owner.pos, owner, now))
    return True


def apply_explosion(explosion, player, ai, now):
    for target in (player, ai):
        if target.pos in explosion.cells and target not in explosion.damaged:
            if now >= target.invulnerable_until:
                target.hearts -= 1
                target.invulnerable_until = now + 650
            explosion.damaged.add(target)


# -------------------- MINIMAX / ALPHA-BETA --------------------
def tactical_actions(grid, pos, bombs, danger=None):
    danger = danger or set()
    blocked_bombs = {b.pos for b in bombs}
    options = []
    for nxt in neighbors(pos):
        if is_open(grid, nxt) and nxt not in blocked_bombs and nxt not in danger:
            options.append(nxt)
    # Stay is only allowed when there is no legal move.
    return options if options else [pos]


def evaluate_state(ai_pos, player_pos, exit_pos, depth):
    ai_exit = manhattan(ai_pos, exit_pos)
    player_exit = manhattan(player_pos, exit_pos)
    distance_between = manhattan(ai_pos, player_pos)
    score = (player_exit - ai_exit) * 10
    score += (8 - min(distance_between, 8)) * 3
    if ai_pos == exit_pos:
        score += 10000
    if player_pos == exit_pos:
        score -= 10000
    return score


def minimax(grid, ai_pos, player_pos, exit_pos, depth, alpha, beta, maximizing, bombs):
    if depth == 0 or ai_pos == exit_pos or player_pos == exit_pos:
        return evaluate_state(ai_pos, player_pos, exit_pos, depth), None
    if maximizing:
        best_value, best_action = -float("inf"), ai_pos
        for action in tactical_actions(grid, ai_pos, bombs):
            value, _ = minimax(grid, action, player_pos, exit_pos, depth - 1,
                               alpha, beta, False, bombs)
            if value > best_value:
                best_value, best_action = value, action
            alpha = max(alpha, best_value)
            if beta <= alpha:
                break
        return best_value, best_action
    best_value = float("inf")
    for action in tactical_actions(grid, player_pos, bombs):
        value, _ = minimax(grid, ai_pos, action, exit_pos, depth - 1,
                           alpha, beta, True, bombs)
        best_value = min(best_value, value)
        beta = min(beta, best_value)
        if beta <= alpha:
            break
    return best_value, None


# -------------------- AI CONTROLLER --------------------
class AIController:
    """Deterministic objective-driven AI. Hard = A* + BFS; Super Hard adds minimax."""
    NAVIGATE = "navigate"
    ESCAPE = "escape"
    WAIT = "wait"
    RETURN = "return"

    def __init__(self, difficulty="HARD"):
        self.difficulty = difficulty
        self.mode = self.NAVIGATE
        self.escape_path = []
        self.escape_transit = set()
        self.return_pos = None
        self.goal_wood = None
        self.wood_stand = None
        self.attempted_stands = set()  # (wood position, firing position)
        self.last_bomb_time = -10**9
        self.attack_goal = None

    def owned_bomb_exists(self, ai, bombs):
        return any(b.owner is ai for b in bombs)

    def owned_explosion_exists(self, ai, explosions):
        return any(e.owner is ai for e in explosions)

    def _path_cost(self, path, grid):
        # A* already chooses the route; this reports its actual weighted cost.
        total = 0
        for pos in path:
            total += 7 if grid[pos[1]][pos[0]] == WOOD else 1
        return total

    def escape_route(self, grid, start, bombs, explosions, own_bomb=None):
        """BFS escape: only the newly planted bomb's blast may be crossed in transit."""
        bomb_cells = {b.pos for b in bombs}
        active_cells = set()
        bomb_danger = set()
        for exp in explosions:
            active_cells.update(exp.cells)
        for bomb in bombs:
            bomb_danger.update(blast_cells(grid, bomb.pos))
        # Bomb blast cells are unsafe destinations, but BFS may cross them
        # while the fuse is still running. Active explosions are never crossed.
        forbidden_destinations = active_cells | bomb_danger
        queue = deque([start])
        came = {start: None}
        goal = None
        while queue:
            cur = queue.popleft()
            if cur != start and cur not in forbidden_destinations and cur not in bomb_cells:
                goal = cur
                break
            for nxt in neighbors(cur):
                if nxt in came or nxt in bomb_cells or nxt in active_cells:
                    continue
                if not is_open(grid, nxt):
                    continue
                # Predicted bomb-blast cells are traversable before detonation,
                # but BFS can only finish outside all of them.
                came[nxt] = cur
                queue.append(nxt)
        if goal is None:
            return []
        path = []
        cur = goal
        while cur != start:
            path.append(cur)
            cur = came[cur]
        path.reverse()
        # 2.5s fuse, 300ms AI decision interval: leave enough timing margin.
        if own_bomb is not None and len(path) > 6:
            return []
        return path

    def plant_bomb(self, grid, ai, bombs, explosions, now, target_wood=None):
        if self.owned_bomb_exists(ai, bombs) or self.owned_explosion_exists(ai, explosions):
            return False
        if now - self.last_bomb_time < 500:
            return False
        trial = Bomb(ai.pos, ai, now)
        if target_wood is not None and target_wood not in blast_cells(grid, ai.pos):
            return False
        escape = self.escape_route(grid, ai.pos, bombs + [trial], explosions, trial)
        if not escape:
            return False
        if not place_bomb(ai, bombs, now):
            return False
        self.return_pos = ai.pos
        self.escape_path = escape
        self.escape_transit = blast_cells(grid, ai.pos)
        self.mode = self.ESCAPE
        self.last_bomb_time = now
        if target_wood is not None:
            self.attempted_stands.add((target_wood, ai.pos))
        return True

    def _reachable_firing_stands(self, grid, ai, wood, bombs, player):
        blocked = {b.pos for b in bombs}
        if player is not None:
            blocked.add(player.pos)
        choices = []
        for stand in neighbors(wood):
            if not is_open(grid, stand) or stand in blocked:
                continue
            if wood not in blast_cells(grid, stand):
                continue
            if (wood, stand) in self.attempted_stands:
                continue
            path = astar(grid, ai.pos, stand, allow_wood=False, blocked=blocked)
            if path or stand == ai.pos:
                choices.append((self._path_cost(path, grid), len(path), stand, path))
        choices.sort(key=lambda v: (v[0], v[1], v[2][1], v[2][0]))
        return choices

    def choose_exit_blocker(self, grid, ai, exit_pos, bombs, player):
        """Run A* to the exit, then clear the first wood obstacle on that route."""
        blocked = {b.pos for b in bombs}
        if player is not None:
            blocked.add(player.pos)
        route = astar(grid, ai.pos, exit_pos, allow_wood=True, blocked=blocked)
        if not route and ai.pos != exit_pos:
            # If the weighted route is currently cut off, inspect every wood tile
            # and choose the nearest reachable firing position, without looping.
            woods = [(x, y) for y in range(1, GRID_SIZE - 1)
                     for x in range(1, GRID_SIZE - 1) if grid[y][x] == WOOD]
        else:
            woods = [pos for pos in route if grid[pos[1]][pos[0]] == WOOD]
            # Keep the route-first policy, but consider other route blockers if
            # the first one has no unused reachable firing side.
        for wood in woods:
            stands = self._reachable_firing_stands(grid, ai, wood, bombs, player)
            if stands:
                _, _, stand, path = stands[0]
                return wood, stand, path
        return None, None, []

    def _attack_stand(self, grid, ai, player, bombs):
        """Find a reachable tile from which a bomb would hit the player's current tile."""
        if player is None:
            return None, []
        blocked = {b.pos for b in bombs} | {player.pos}
        candidates = []
        for y in range(1, GRID_SIZE - 1):
            for x in range(1, GRID_SIZE - 1):
                stand = (x, y)
                if stand != ai.pos and not is_open(grid, stand):
                    continue
                if stand in blocked or player.pos not in blast_cells(grid, stand):
                    continue
                path = astar(grid, ai.pos, stand, allow_wood=False, blocked=blocked)
                if path or stand == ai.pos:
                    candidates.append((len(path), manhattan(stand, player.pos), stand, path))
        candidates.sort(key=lambda v: (v[0], v[1], v[2][1], v[2][0]))
        return (candidates[0][2], candidates[0][3]) if candidates else (None, [])

    def _minimax_objective(self, grid, ai, player, exit_pos, objective, bombs, depth=4):
        """Alpha-beta evaluates whether to pursue the exit or a tactical attack tile."""
        def score(a_pos, p_pos, remaining):
            if a_pos == exit_pos:
                return 100000
            if p_pos == exit_pos:
                return -100000
            a_to_goal = manhattan(a_pos, objective)
            a_to_exit = manhattan(a_pos, exit_pos)
            p_to_exit = manhattan(p_pos, exit_pos)
            proximity = manhattan(a_pos, p_pos)
            value = -18 * a_to_goal - 3 * a_to_exit + 5 * p_to_exit
            if objective != exit_pos:
                value += max(0, 7 - proximity) * 5
            return value

        def search(a_pos, p_pos, d, alpha, beta, maximizing):
            if d == 0 or a_pos == exit_pos or p_pos == exit_pos:
                return score(a_pos, p_pos, d)
            if maximizing:
                value = -float('inf')
                actions = tactical_actions(grid, a_pos, bombs)
                for nxt in actions:
                    value = max(value, search(nxt, p_pos, d - 1, alpha, beta, False))
                    alpha = max(alpha, value)
                    if beta <= alpha:
                        break
                return value
            value = float('inf')
            actions = tactical_actions(grid, p_pos, bombs)
            for nxt in actions:
                value = min(value, search(a_pos, nxt, d - 1, alpha, beta, True))
                beta = min(beta, value)
                if beta <= alpha:
                    break
            return value

        return search(ai.pos, player.pos, depth, -float('inf'), float('inf'), True)

    def choose_superhard_plan(self, grid, ai, player, exit_pos, bombs):
        blocked = {b.pos for b in bombs} | {player.pos}
        exit_path = astar(grid, ai.pos, exit_pos, allow_wood=True, blocked=blocked)
        exit_score = self._minimax_objective(grid, ai, player, exit_pos,
                                             exit_pos, bombs)

        # Once an attack has been selected, keep that tactical destination
        # until reached (or clearly invalidated). This prevents target-switching
        # every frame when the player moves one tile.
        if self.attack_goal is not None:
            if manhattan(self.attack_goal, player.pos) > BLAST_RANGE + 2:
                self.attack_goal = None
            else:
                path = astar(grid, ai.pos, self.attack_goal, allow_wood=False,
                              blocked=blocked)
                if path or ai.pos == self.attack_goal:
                    return "ATTACK", self.attack_goal, path
                self.attack_goal = None

        attack_stand, attack_path = self._attack_stand(grid, ai, player, bombs)
        if attack_stand is not None:
            attack_score = self._minimax_objective(grid, ai, player, exit_pos,
                                                   attack_stand, bombs)
            # Attack only when alpha-beta says the tactical opportunity is
            # better than continuing the exit race; do not chase indefinitely.
            if attack_score > exit_score + 12:
                self.attack_goal = attack_stand
                return "ATTACK", attack_stand, attack_path
        return "EXIT", exit_pos, exit_path

    def _move_astar_step(self, ai, goal, grid, bombs, player=None):
        blocked = {b.pos for b in bombs}
        if player is not None:
            blocked.add(player.pos)
        path = astar(grid, ai.pos, goal, allow_wood=False, blocked=blocked)
        if not path:
            return False
        step = path[0]
        if not is_open(grid, step) or step in blocked:
            return False
        ai.pos = step
        return True

    def navigate(self, grid, ai, player, exit_pos, bombs, explosions, now):
        # A* is run at every objective decision. BFS is reserved for bomb escape.
        if ai.pos in predicted_danger(grid, bombs, explosions):
            self.escape_path = self.escape_route(grid, ai.pos, bombs, explosions)
            self.mode = self.ESCAPE if self.escape_path else self.WAIT
            return
        if self.owned_bomb_exists(ai, bombs) or self.owned_explosion_exists(ai, explosions):
            self.mode = self.WAIT
            return

        # After the bomb detonates, return to the exact firing tile and re-run A*.
        if self.return_pos is not None and ai.pos != self.return_pos:
            if self._move_astar_step(ai, self.return_pos, grid, bombs, player):
                return
            # If the old tile became inaccessible, discard it rather than oscillate.
            self.return_pos = None
        elif self.return_pos == ai.pos:
            self.return_pos = None

        # In Super Hard, alpha-beta decides whether an immediate tactical attack
        # is worth abandoning the exit route. Hard never chases the player.
        if self.difficulty == "SUPER_HARD":
            decision, goal, path = self.choose_superhard_plan(
                grid, ai, player, exit_pos, bombs)
            if decision == "ATTACK":
                if ai.pos == goal:
                    # The player may have moved while the AI was approaching.
                    # Never waste a bomb on an empty tile.
                    if player.pos in blast_cells(grid, ai.pos):
                        if self.plant_bomb(grid, ai, bombs, explosions, now):
                            self.attack_goal = None
                            return
                    self.attack_goal = None
                else:
                    if path:
                        self._move_astar_step(ai, goal, grid, bombs, player)
                        return
        # Always recalculate the shortest weighted route to the exit after
        # returning from a bomb. Clear only a wooden obstacle on that route.
        wood, stand, path = self.choose_exit_blocker(
            grid, ai, exit_pos, bombs, player)
        if wood is not None and stand is not None:
            self.goal_wood, self.wood_stand = wood, stand
            if ai.pos == stand:
                if self.plant_bomb(grid, ai, bombs, explosions, now, wood):
                    return
                # Mark this firing side unusable and let the next A* decision
                # select another side/obstacle instead of standing still.
                self.attempted_stands.add((wood, stand))
                self.goal_wood = self.wood_stand = None
                return
            if path:
                self._move_astar_step(ai, stand, grid, bombs, player)
                return

        # No destructible obstacle blocks the chosen route: take A* to Exit.
        if ai.pos != exit_pos:
            path = astar(grid, ai.pos, exit_pos, allow_wood=False,
                         blocked={b.pos for b in bombs} | {player.pos})
            if path:
                step = path[0]
                if is_open(grid, step) and step != player.pos and not any(b.pos == step for b in bombs):
                    ai.pos = step

    def update(self, grid, ai, player, exit_pos, bombs, explosions, now):
        owned_bomb = self.owned_bomb_exists(ai, bombs)
        owned_explosion = self.owned_explosion_exists(ai, explosions)
        danger = predicted_danger(grid, bombs, explosions)

        if self.mode == self.ESCAPE:
            while self.escape_path and self.escape_path[0] == ai.pos:
                self.escape_path.pop(0)
            if self.escape_path:
                step = self.escape_path[0]
                # Do not enter an active explosion. Before detonation, own blast
                # cells may be crossed only along the precomputed BFS escape path.
                active = any(step in exp.cells for exp in explosions)
                if (not active and is_open(grid, step)
                        and not any(b.pos == step for b in bombs)):
                    self.escape_path.pop(0)
                    ai.pos = step
                else:
                    own = next((b for b in bombs if b.owner is ai), None)
                    self.escape_path = self.escape_route(grid, ai.pos, bombs, explosions, own)
            if not self.escape_path:
                if owned_bomb or owned_explosion or ai.pos in danger:
                    self.mode = self.WAIT
                else:
                    self.mode = self.RETURN if self.return_pos is not None else self.NAVIGATE
                    self.escape_transit.clear()
            return

        if self.mode == self.WAIT:
            if ai.pos in danger:
                own = next((b for b in bombs if b.owner is ai), None)
                self.escape_path = self.escape_route(grid, ai.pos, bombs, explosions, own)
                if self.escape_path:
                    self.mode = self.ESCAPE
            elif not owned_bomb and not owned_explosion:
                self.mode = self.RETURN if self.return_pos is not None else self.NAVIGATE
            return

        # RETURN and NAVIGATE both re-run A* through navigate().
        self.mode = self.NAVIGATE
        self.navigate(grid, ai, player, exit_pos, bombs, explosions, now)

# -------------------- SUDDEN DEATH --------------------
def apply_sudden_death(grid, ring, player, ai, bombs, exit_pos):
    """Close one more outer ring; occupied cells remain open until vacated."""
    if ring <= 0:
        return
    low, high = ring - 1, GRID_SIZE - ring
    occupied = {player.pos, ai.pos} | {b.pos for b in bombs}
    for x in range(low, high + 1):
        for pos in ((x, low), (x, high)):
            if pos not in occupied and pos != exit_pos:
                grid[pos[1]][pos[0]] = STONE
    for y in range(low, high + 1):
        for pos in ((low, y), (high, y)):
            if pos not in occupied and pos != exit_pos:
                grid[pos[1]][pos[0]] = STONE


def update_sudden_death(grid, elapsed, ring, player, ai, bombs, exit_pos):
    if elapsed < SUDDEN_DEATH_START:
        return ring
    target_ring = min(MAX_RING, 1 + (elapsed - SUDDEN_DEATH_START) // SUDDEN_DEATH_INTERVAL)
    while ring < target_ring:
        ring += 1
        apply_sudden_death(grid, ring, player, ai, bombs, exit_pos)
    return ring


# -------------------- DRAWING --------------------
def draw_world(grid, exit_pos, player, ai, bombs, explosions):
    screen.fill(BLACK)
    for y in range(GRID_SIZE):
        for x in range(GRID_SIZE):
            tile = grid[y][x]
            rect = pygame.Rect(x * TILE_SIZE, y * TILE_SIZE, TILE_SIZE, TILE_SIZE)
            color = FLOOR
            if tile == STONE:
                color = STONE_COLOR
            elif tile == WOOD:
                color = WOOD_COLOR
            elif tile == EXIT:
                color = EXIT_COLOR
            pygame.draw.rect(screen, color, rect)
            pygame.draw.rect(screen, GRID_LINE, rect, 1)
            if tile == WOOD:
                pygame.draw.line(screen, (90, 55, 30), rect.topleft, rect.bottomright, 3)
                pygame.draw.line(screen, (90, 55, 30), rect.topright, rect.bottomleft, 3)
            elif tile == STONE:
                pygame.draw.rect(screen, (125, 132, 142), rect, 2)

    ex, ey = exit_pos
    label = small_font.render("EXIT", True, WHITE)
    screen.blit(label, (ex * TILE_SIZE + 7, ey * TILE_SIZE + 18))
    for bomb in bombs:
        bx, by = bomb.pos
        center = (bx * TILE_SIZE + TILE_SIZE // 2, by * TILE_SIZE + TILE_SIZE // 2)
        pygame.draw.circle(screen, YELLOW, center, TILE_SIZE // 4)
        pygame.draw.circle(screen, BLACK, center, TILE_SIZE // 4, 2)
        pygame.draw.line(screen, ORANGE, (center[0] + 5, center[1] - 12),
                         (center[0] + 12, center[1] - 20), 3)
    for exp in explosions:
        for x, y in exp.cells:
            rect = pygame.Rect(x * TILE_SIZE + 3, y * TILE_SIZE + 3,
                               TILE_SIZE - 6, TILE_SIZE - 6)
            pygame.draw.rect(screen, ORANGE, rect, border_radius=5)
            pygame.draw.rect(screen, YELLOW, rect, 3, border_radius=5)
    player.draw()
    ai.draw()


def draw_hud(player, ai, elapsed, status, ring, difficulty="HARD"):
    top = GRID_SIZE * TILE_SIZE
    pygame.draw.rect(screen, BLACK, (0, top, WIDTH, HUD_HEIGHT))
    p = font.render(f"PLAYER Hearts: {player.hearts}", True, BLUE)
    a = font.render(f"AI Hearts: {ai.hearts}", True, RED)
    remaining = max(0, MATCH_LIMIT - elapsed)
    timer = font.render(f"Time: {remaining // 60000}:{(remaining // 1000) % 60:02d}", True, WHITE)
    screen.blit(p, (10, top + 8))
    screen.blit(a, (WIDTH // 2 + 5, top + 8))
    screen.blit(timer, (10, top + 42))
    sd = small_font.render(f"Sudden Death ring: {ring}/{MAX_RING}", True, YELLOW)
    screen.blit(sd, (WIDTH // 2 + 5, top + 45))
    mode_text = small_font.render(f"Mode: {difficulty}  (1: HARD / 2: SUPER HARD)", True, MUTED)
    screen.blit(mode_text, (10, top + 62))
    help_text = small_font.render("Arrows: move   SPACE: bomb   R: restart   ESC: quit", True, MUTED)
    screen.blit(help_text, (85, top + 78))
    if status:
        message = big_font.render(status, True, YELLOW)
        screen.blit(message, message.get_rect(center=(WIDTH // 2, top + 25)))


def new_game(difficulty="HARD"):
    grid, exit_pos = generate_map()
    starting_hearts = 1 if difficulty == "SUPER_HARD" else 3
    player = Player(1, 1, BLUE, "Player", starting_hearts)
    ai = Player(9, 9, RED, "AI", starting_hearts)
    return grid, exit_pos, player, ai, [], [], pygame.time.get_ticks(), None


# -------------------- MAIN LOOP --------------------
def select_difficulty():
    selected = "HARD"
    choosing = True
    while choosing:
        screen.fill(BLACK)
        title = big_font.render("MAZE BOMBER AI", True, WHITE)
        hard = font.render("Press 1: HARD  (A* + BFS)", True, YELLOW if selected == "HARD" else WHITE)
        super_hard = font.render("Press 2: SUPER HARD  (A* + BFS + Minimax + Alpha-Beta)", True,
                                 YELLOW if selected == "SUPER_HARD" else WHITE)
        note = small_font.render("SUPER HARD: both players have 1 heart", True, MUTED)
        screen.blit(title, title.get_rect(center=(WIDTH // 2, HEIGHT // 2 - 70)))
        screen.blit(hard, hard.get_rect(center=(WIDTH // 2, HEIGHT // 2 - 10)))
        screen.blit(super_hard, super_hard.get_rect(center=(WIDTH // 2, HEIGHT // 2 + 30)))
        screen.blit(note, note.get_rect(center=(WIDTH // 2, HEIGHT // 2 + 75)))
        pygame.display.flip()
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                pygame.quit()
                raise SystemExit
            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_1:
                    selected = "HARD"
                    choosing = False
                elif event.key == pygame.K_2:
                    selected = "SUPER_HARD"
                    choosing = False
                elif event.key == pygame.K_ESCAPE:
                    pygame.quit()
                    raise SystemExit
        clock.tick(FPS)
    return selected

difficulty = select_difficulty()
grid, exit_pos, player, ai, bombs, explosions, game_start, game_over = new_game(difficulty)
ai_controller = AIController(difficulty)
last_player_move = 0
last_ai_move = 0
sudden_death_ring = 0
running = True

while running:
    clock.tick(FPS)
    now = pygame.time.get_ticks()
    elapsed = now - game_start

    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            running = False
        elif event.type == pygame.KEYDOWN:
            if event.key == pygame.K_ESCAPE:
                running = False
            elif event.key == pygame.K_r:
                grid, exit_pos, player, ai, bombs, explosions, game_start, game_over = new_game(difficulty)
                ai_controller = AIController(difficulty)
                last_player_move = last_ai_move = 0
                sudden_death_ring = 0
            elif event.key == pygame.K_SPACE and game_over is None:
                place_bomb(player, bombs, now)

    if game_over is None:
        # Player movement
        keys = pygame.key.get_pressed()
        if now - last_player_move >= MOVE_DELAY:
            dx = dy = 0
            if keys[pygame.K_UP]:
                dy = -1
            elif keys[pygame.K_DOWN]:
                dy = 1
            elif keys[pygame.K_LEFT]:
                dx = -1
            elif keys[pygame.K_RIGHT]:
                dx = 1
            if dx or dy:
                player.move_to((player.pos[0] + dx, player.pos[1] + dy), grid, bombs)
                last_player_move = now

        # Detonate expired bombs
        for bomb in bombs[:]:
            if now - bomb.place_time >= BOMB_TIMER:
                cells = blast_cells(grid, bomb.pos)
                for x, y in cells:
                    if grid[y][x] == WOOD:
                        grid[y][x] = EMPTY
                explosions.append(Explosion(cells, now, bomb.owner))
                bombs.remove(bomb)

        # Chain reactions
        changed = True
        while changed:
            changed = False
            for bomb in bombs[:]:
                if any(bomb.pos in exp.cells for exp in explosions):
                    cells = blast_cells(grid, bomb.pos)
                    for x, y in cells:
                        if grid[y][x] == WOOD:
                            grid[y][x] = EMPTY
                    explosions.append(Explosion(cells, now, bomb.owner))
                    bombs.remove(bomb)
                    changed = True

        # Damage and remove expired explosions
        for exp in explosions:
            apply_explosion(exp, player, ai, now)
        explosions = [e for e in explosions if now - e.start_time < EXPLOSION_TIME]

        # Sudden Death closes additional rings every 10 seconds after minute 3
        sudden_death_ring = update_sudden_death(
            grid, elapsed, sudden_death_ring, player, ai, bombs, exit_pos
        )

        # AI update
        if now - last_ai_move >= AI_MOVE_DELAY and ai.hearts > 0:
            last_ai_move = now
            ai_controller.update(grid, ai, player, exit_pos, bombs, explosions, now)

        # End conditions
        if player.pos == exit_pos:
            game_over = "YOU ESCAPED! YOU WIN"
        elif ai.pos == exit_pos:
            game_over = "AI ESCAPED! AI WINS"
        elif player.hearts <= 0:
            game_over = "YOU WERE BOMBED! AI WINS"
        elif ai.hearts <= 0:
            game_over = "AI DESTROYED! YOU WIN"
        elif elapsed >= MATCH_LIMIT:
            if player.hearts > ai.hearts:
                game_over = "TIME UP - YOU WIN"
            elif ai.hearts > player.hearts:
                game_over = "TIME UP - AI WINS"
            else:
                game_over = "TIME UP - DRAW"

    draw_world(grid, exit_pos, player, ai, bombs, explosions)
    draw_hud(player, ai, elapsed, game_over or "", sudden_death_ring, difficulty)
    pygame.display.flip()

pygame.quit()
