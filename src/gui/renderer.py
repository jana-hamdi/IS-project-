
import os
import pygame

from ..settings import (
    BOARD_ROWS,
    BOARD_COLS,
    EMPTY,
    STONE,
    WOOD,
    EXIT,
)

TILE_SIZE = 48

ASSETS_DIR = os.path.join(
    os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))),
    "Assets"
)

IMAGES_DIR = os.path.join(ASSETS_DIR, "images")


class Renderer:
    def __init__(self, screen):
        self.screen = screen

        self.board_width = BOARD_COLS * TILE_SIZE
        self.board_height = BOARD_ROWS * TILE_SIZE

        self.board_x = 24
        self.board_y = 90

        self.panel_x = self.board_x + self.board_width + 28

        self.font = pygame.font.SysFont("arial", 22, bold=True)
        self.small_font = pygame.font.SysFont("arial", 17)
        self.title_font = pygame.font.SysFont("arial", 30, bold=True)

        self.images = {}
        self.explosion_effects = []
        self._load_images()

    def _load_image(self, filename):
        path = os.path.join(IMAGES_DIR, filename)

        if not os.path.isfile(path):
            raise FileNotFoundError(
                f"Image file not found: {path}"
            )

        image = pygame.image.load(path).convert_alpha()
        return pygame.transform.scale(
            image,
            (TILE_SIZE, TILE_SIZE)
        )

    def _load_images(self):
        filenames = [
            "floor.png",
            "wall.png",
            "box.png",
            "exit.png",
            "bomb.png",
            "explosion.png",
            "explosion_star.png",
            "heart.png",
        ]

        for filename in filenames:
            name = filename.replace(".png", "")
            self.images[name] = self._load_image(filename)

        directions = ["up", "down", "left", "right"]

        for direction in directions:
            player_name = f"bomber_player_{direction}"
            ai_name = f"robot_ai_{direction}"

            self.images[player_name] = self._load_image(
                player_name + ".png"
            )

            self.images[ai_name] = self._load_image(
                ai_name + ".png"
            )

    def _draw_text(self, text, x, y, font=None, color=(255, 255, 255)):
        if font is None:
            font = self.small_font

        surface = font.render(str(text), True, color)
        self.screen.blit(surface, (x, y))

    def _draw_board(self, board):
        for row in range(BOARD_ROWS):
            for col in range(BOARD_COLS):
                x = self.board_x + col * TILE_SIZE
                y = self.board_y + row * TILE_SIZE

                # Floor underneath every tile
                self.screen.blit(
                    self.images["floor"],
                    (x, y)
                )

                cell = board[row][col]

                if cell == STONE:
                    image = self.images["wall"]

                elif cell == WOOD:
                    image = self.images["box"]

                elif cell == EXIT:
                    image = self.images["exit"]

                else:
                    image = None

                if image is not None:
                    self.screen.blit(image, (x, y))

    def _draw_bombs(self, bombs):
        for bomb in bombs:
            if bomb.exploded:
                continue

            row, col = bomb.position

            x = self.board_x + col * TILE_SIZE
            y = self.board_y + row * TILE_SIZE

            self.screen.blit(
                self.images["bomb"],
                (x, y)
            )

    def _draw_character(self, position, character, direction):
        row, col = position

        direction = direction.lower()

        if direction not in ("up", "down", "left", "right"):
            direction = "down"

        image_name = f"{character}_{direction}"

        x = self.board_x + col * TILE_SIZE
        y = self.board_y + row * TILE_SIZE

        self.screen.blit(
            self.images[image_name],
            (x, y)
        )

    def _draw_hearts(self, player, x, y):
        heart_image = self.images["heart"]

        for index in range(player.hearts):
            self.screen.blit(
                heart_image,
                (x + index * 30, y)
            )


    def _draw_hud(self, state):
        panel_width = self.screen.get_width() - self.panel_x - 24

        panel_rect = pygame.Rect(
            self.panel_x,
            self.board_y,
            panel_width,
            self.board_height
        )

        pygame.draw.rect(
            self.screen,
            (35, 39, 55),
            panel_rect,
            border_radius=12
        )

        pygame.draw.rect(
            self.screen,
            (80, 90, 115),
            panel_rect,
            width=2,
            border_radius=12
        )

        x = self.panel_x + 18
        y = self.board_y + 20

        self._draw_text("GAME STATUS", x, y, self.title_font)

        y += 65

        self._draw_text("Difficulty:", x, y, self.font)
        self._draw_text(state.difficulty, x, y + 30)

        y += 85

        self._draw_text("PLAYER", x, y, self.font)
        self._draw_hearts(state.player, x, y + 35)

        y += 95

        self._draw_text("AI", x, y, self.font)
        self._draw_hearts(state.ai, x, y + 35)

        y += 90

        self._draw_text(
            f"Time: {max(0, int(state.remaining_time))}s",
            x,
            y,
            self.font
        )

    def add_explosion(self, affected_cells, duration=350):
        """Register an explosion visual effect."""
        self.explosion_effects.append({
            "cells": list(affected_cells),
            "start_time": pygame.time.get_ticks(),
            "duration": duration,
        })

    def _draw_explosion_effects(self):
        current_time = pygame.time.get_ticks()
        active_effects = []

        for effect in self.explosion_effects:
            elapsed = current_time - effect["start_time"]

            if elapsed >= effect["duration"]:
                continue

            if (elapsed // 80) % 2 == 0:
                image = self.images["explosion"]
            else:
                image = self.images["explosion_star"]

            for row, col in effect["cells"]:
                x = self.board_x + col * TILE_SIZE
                y = self.board_y + row * TILE_SIZE

                self.screen.blit(image, (x, y))

            active_effects.append(effect)

        self.explosion_effects = active_effects

    def draw(
        self,
        state,
        player_direction="down",
        ai_direction="down",
    ):
        self.screen.fill((20, 23, 34))

        self._draw_text(
            "BOMB MAZE",
            self.board_x,
            25,
            self.title_font
        )

        self._draw_board(state.board)

        # Bombs first, then explosion effects, then characters.
        self._draw_bombs(state.bombs)
        self._draw_explosion_effects()

        self._draw_character(
            state.player.position,
            "bomber_player",
            player_direction
        )

        self._draw_character(
            state.ai.position,
            "robot_ai",
            ai_direction
        )

        self._draw_hud(state)

        pygame.display.flip()
