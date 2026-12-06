
"""Pygame preview for testing map generation and player movement."""

import pygame

from ..board import create_board
from ..player import Player, move_player
from ..settings import (
    BOARD_ROWS,
    BOARD_COLS,
    EMPTY,
    STONE,
    WOOD,
    EXIT,
    PLAYER_START,
    AI_START,
)

CELL = 48
BOARD_X = 24
BOARD_Y = 88
PANEL_W = 360
WIDTH = BOARD_X * 2 + BOARD_COLS * CELL + PANEL_W
HEIGHT = BOARD_Y + BOARD_ROWS * CELL + 28

COLORS = {
    "background": (25, 29, 38),
    "panel": (35, 41, 53),
    "grid": (65, 73, 88),
    "empty": (222, 224, 218),
    "stone": (75, 83, 96),
    "wood": (151, 94, 52),
    "exit": (55, 170, 105),
    "player": (45, 115, 225),
    "ai": (205, 65, 65),
    "text": (245, 246, 248),
    "muted": (185, 192, 203),
}


def draw_text(screen, font, text, position, color=None):
    surface = font.render(str(text), True, color or COLORS["text"])
    screen.blit(surface, position)


def generate(difficulty):
    return create_board(difficulty=difficulty)


def draw_marker(screen, font, position, color, label):
    row, col = position

    center = (
        BOARD_X + col * CELL + CELL // 2,
        BOARD_Y + row * CELL + CELL // 2,
    )

    pygame.draw.circle(screen, color, center, 15)

    marker = font.render(label, True, (255, 255, 255))
    screen.blit(marker, marker.get_rect(center=center))


def main():
    pygame.init()

    pygame.display.set_caption("Bomb Maze - Map & Movement Test")

    screen = pygame.display.set_mode((WIDTH, HEIGHT))
    clock = pygame.time.Clock()

    title_font = pygame.font.SysFont("arial", 27, bold=True)
    font = pygame.font.SysFont("arial", 19)
    small_font = pygame.font.SysFont("arial", 16)

    difficulty = "HARD"

    # Generate the first map and initialize the player.
    board, result = generate(difficulty)
    player = Player(name="Player", position=PLAYER_START)

    message = "Use ARROW KEYS to move."
    reached_exit = False

    # Pygame keys mapped to the direction names used in player.py.
    movement_keys = {
        pygame.K_UP: "UP",
        pygame.K_DOWN: "DOWN",
        pygame.K_LEFT: "LEFT",
        pygame.K_RIGHT: "RIGHT",
    }

    running = True

    while running:

        for event in pygame.event.get():

            if event.type == pygame.QUIT:
                running = False

            elif event.type == pygame.KEYDOWN:

                if event.key == pygame.K_ESCAPE:
                    running = False

                # Reset: generate a new map and reset player position.
                elif event.key == pygame.K_r:
                    try:
                        board, result = generate(difficulty)
                        player = Player(
                            name="Player",
                            position=PLAYER_START
                        )
                        reached_exit = False
                        message = "New map generated. Player reset."

                    except RuntimeError as error:
                        message = str(error)

                # Switch to HARD.
                elif event.key == pygame.K_h:
                    difficulty = "HARD"

                    try:
                        board, result = generate(difficulty)
                        player = Player(
                            name="Player",
                            position=PLAYER_START
                        )
                        reached_exit = False
                        message = "HARD map generated."

                    except RuntimeError as error:
                        message = str(error)

                # Switch to SUPER HARD.
                elif event.key == pygame.K_s:
                    difficulty = "SUPER_HARD"

                    try:
                        board, result = generate(difficulty)
                        player = Player(
                            name="Player",
                            position=PLAYER_START
                        )
                        reached_exit = False
                        message = "SUPER HARD map generated."

                    except RuntimeError as error:
                        message = str(error)

                # Player movement.
                elif event.key in movement_keys and not reached_exit:

                    direction = movement_keys[event.key]

                    old_position = player.position

                    moved = move_player(
                        player=player,
                        direction=direction,
                        board=board,
                        other_position=AI_START,
                    )

                    if moved:

                        if board[player.position[0]][player.position[1]] == EXIT:
                            reached_exit = True
                            message = "PLAYER REACHED THE EXIT!"

                        else:
                            message = (
                                f"Moved {direction}. "
                                f"Position: {player.position}"
                            )

                    else:
                        message = (
                            f"Cannot move {direction}! "
                            "Blocked or outside the map."
                        )

        # ---------------- DRAW SCREEN ----------------

        screen.fill(COLORS["background"])

        draw_text(
            screen,
            title_font,
            "BOMB MAZE - MOVEMENT TEST",
            (24, 20),
        )

        draw_text(
            screen,
            font,
            f"Difficulty: {difficulty}",
            (24, 55),
            COLORS["muted"],
        )

        # Draw the board.
        for row in range(BOARD_ROWS):
            for col in range(BOARD_COLS):

                tile = board[row][col]

                color = {
                    EMPTY: COLORS["empty"],
                    STONE: COLORS["stone"],
                    WOOD: COLORS["wood"],
                    EXIT: COLORS["exit"],
                }.get(tile, COLORS["empty"])

                rect = pygame.Rect(
                    BOARD_X + col * CELL,
                    BOARD_Y + row * CELL,
                    CELL,
                    CELL,
                )

                pygame.draw.rect(screen, color, rect)
                pygame.draw.rect(screen, COLORS["grid"], rect, 1)

                if tile == WOOD:
                    pygame.draw.line(
                        screen,
                        (205, 153, 104),
                        rect.topleft,
                        rect.bottomright,
                        2,
                    )

                    pygame.draw.line(
                        screen,
                        (205, 153, 104),
                        rect.topright,
                        rect.bottomleft,
                        2,
                    )

                elif tile == STONE:
                    pygame.draw.rect(
                        screen,
                        (105, 114, 128),
                        rect.inflate(-10, -10),
                        2,
                    )

                elif tile == EXIT:
                    label = small_font.render(
                        "EXIT",
                        True,
                        (255, 255, 255),
                    )

                    screen.blit(
                        label,
                        label.get_rect(center=rect.center),
                    )

        # Draw the AI at its fixed starting position.
        draw_marker(
            screen,
            small_font,
            AI_START,
            COLORS["ai"],
            "AI",
        )

        # Draw the player at their CURRENT position.
        draw_marker(
            screen,
            small_font,
            player.position,
            COLORS["player"],
            "P",
        )

        # ---------------- INFORMATION PANEL ----------------

        panel_x = BOARD_X + BOARD_COLS * CELL + 24

        panel = pygame.Rect(
            panel_x - 10,
            BOARD_Y,
            PANEL_W - 20,
            BOARD_ROWS * CELL,
        )

        pygame.draw.rect(
            screen,
            COLORS["panel"],
            panel,
            border_radius=10,
        )

        y = BOARD_Y + 18

        draw_text(
            screen,
            font,
            "MOVEMENT TEST",
            (panel_x + 8, y),
        )

        y += 38

        draw_text(
            screen,
            small_font,
            "Arrow Keys: Move Player",
            (panel_x + 8, y),
            COLORS["muted"],
        )

        y += 27

        draw_text(
            screen,
            small_font,
            "Player position:",
            (panel_x + 8, y),
            COLORS["muted"],
        )

        y += 23

        draw_text(
            screen,
            font,
            str(player.position),
            (panel_x + 8, y),
            COLORS["player"],
        )

        y += 35

        draw_text(
            screen,
            small_font,
            "AI position:",
            (panel_x + 8, y),
            COLORS["muted"],
        )

        y += 23

        draw_text(
            screen,
            font,
            str(AI_START),
            (panel_x + 8, y),
            COLORS["ai"],
        )

        y += 42

        draw_text(
            screen,
            font,
            "MAP VALIDATION",
            (panel_x + 8, y),
        )

        y += 32

        status = (
            "VALID MAP"
            if result.get("valid")
            else "INVALID MAP"
        )

        status_color = (
            (90, 220, 140)
            if result.get("valid")
            else (245, 100, 100)
        )

        draw_text(
            screen,
            font,
            status,
            (panel_x + 8, y),
            status_color,
        )

        y += 35

        details = [
            f"Player min blasts: {result.get('player_min_bombs', 'N/A')}",
            f"AI min blasts: {result.get('ai_min_bombs', 'N/A')}",
            f"Required minimum: {result.get('required_min_bombs', 'N/A')}",
            f"Shared arena: {result.get('shared_arena_cells', 'N/A')}",
            f"Attack lanes: {result.get('potential_attack_lanes', 'N/A')}",
        ]

        for line in details:
            draw_text(
                screen,
                small_font,
                line,
                (panel_x + 8, y),
                COLORS["muted"],
            )
            y += 26

        # ---------------- FOOTER ----------------

        draw_text(
            screen,
            small_font,
            "H: HARD   S: SUPER HARD   R: RESET   ESC: QUIT",
            (24, HEIGHT - 25),
            COLORS["muted"],
        )

        draw_text(
            screen,
            small_font,
            message,
            (24, HEIGHT - 48),
            (90, 220, 140) if reached_exit else COLORS["text"],
        )

        pygame.display.flip()
        clock.tick(30)

    pygame.quit()


if __name__ == "__main__":
    main()
