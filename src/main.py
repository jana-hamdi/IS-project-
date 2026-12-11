
import pygame

from Assets.menu.menu import show_menu

from .board import create_board
from .game_state import create_game_state
from .player import move_player
from .ai.ai_controller import choose_ai_action
from .bomb_manager import place_bomb, update_bombs
from .combat import update_game_status
from .sound_manager import SoundManager
from .gui.renderer import Renderer


# Window settings
MENU_SIZE = (600, 640)
GAME_SIZE = (850, 650)
FPS = 60

# Timing
PLAYER_MOVE_DELAY = 0.18
AI_THINK_DELAY = 0.45


DIRECTION_KEYS = {
    pygame.K_UP: "UP",
    pygame.K_DOWN: "DOWN",
    pygame.K_LEFT: "LEFT",
    pygame.K_RIGHT: "RIGHT",
}

RENDER_DIRECTIONS = {
    "UP": "up",
    "DOWN": "down",
    "LEFT": "left",
    "RIGHT": "right",
}


def get_difficulty(menu_choice):
    """
    Convert the menu selection into the actual AI difficulty.

    escape -> HARD
    fight  -> SUPER_HARD
    """

    choice = str(menu_choice).strip().lower()

    difficulty_map = {
        "hard": "HARD",
        "escape": "HARD",
        "super_hard": "SUPER_HARD",
        "super hard": "SUPER_HARD",
        "fight": "SUPER_HARD",
    }

    if choice not in difficulty_map:
        raise ValueError(f"Unknown difficulty selection: {menu_choice}")

    return difficulty_map[choice]


def create_new_game(difficulty):
    """Generate a valid board and initialize the game state."""

    board, validation_result = create_board(difficulty=difficulty)

    state = create_game_state(
        board=board,
        difficulty=difficulty
    )

    return state


def check_exit_condition(state):
    """Check whether either player has reached the exit."""

    if state.game_status != "RUNNING":
        return

    if state.player.position == state.exit_position:
        state.game_status = "PLAYER_WON"

    elif state.ai.position == state.exit_position:
        state.game_status = "PLAYER_LOST"


def execute_ai_action(state, sounds):
    """Ask the existing AI controller for a decision and execute it."""

    action = choose_ai_action(state)

    print(
        f"[AI DEBUG] Difficulty: {state.difficulty} | "
        f"Action: {action.action_type} | "
        f"Direction: {action.direction} | "
        f"Target: {action.target_pos} | "
        f"Position: {state.ai.position}"
    )

    # AI movement
    if action.action_type == "MOVE":

        if action.direction:

            moved = move_player(
                state.ai,
                action.direction,
                state.board,
                other_position=state.player.position
            )

            print(
                f"[AI DEBUG] Move attempted: {action.direction} | "
                f"Success: {moved} | "
                f"New position: {state.ai.position}"
            )

            if moved:
                return action.direction

    # AI places a bomb
    elif action.action_type == "PLACE_BOMB":

        bomb = place_bomb(state, state.ai)

        print(f"[AI DEBUG] Bomb placed: {bomb is not None}")

        if bomb is not None:

            sounds.play("bomb_place")

            # Temporary debugging for HARD AI escape behavior
            if state.difficulty == "HARD":

                from .ai.danger import (
                    is_ai_in_danger,
                    get_danger_zones,
                    find_escape_path
                )

                print("\n========== HARD ESCAPE DEBUG ==========")
                print("AI Position:", state.ai.position)
                print("Bomb Position:", bomb.position)
                print("Bomb Remaining:", bomb.remaining_time())
                print("AI In Danger:", is_ai_in_danger(state))
                print("Danger Zones:", get_danger_zones(state))
                print("Escape Path:", find_escape_path(state))
                print("=======================================\n")

    # AI decides to wait
    elif action.action_type == "WAIT":

        print("[AI DEBUG] AI decided to WAIT")

    return None


def draw_result(screen, state):
    """Display the final game result."""

    overlay = pygame.Surface(GAME_SIZE, pygame.SRCALPHA)
    overlay.fill((0, 0, 0, 175))
    screen.blit(overlay, (0, 0))

    title_font = pygame.font.SysFont("arial", 42, bold=True)
    info_font = pygame.font.SysFont("arial", 23)

    if state.game_status == "PLAYER_WON":
        title = "YOU WIN!"

    elif state.game_status == "PLAYER_LOST":
        title = "YOU LOSE!"

    else:
        title = "DRAW!"

    title_surface = title_font.render(
        title,
        True,
        (255, 220, 100)
    )

    title_rect = title_surface.get_rect(
        center=(GAME_SIZE[0] // 2, GAME_SIZE[1] // 2 - 35)
    )

    screen.blit(title_surface, title_rect)

    info = info_font.render(
        "Press R to play again | ESC to return to menu | Q to quit",
        True,
        (255, 255, 255)
    )

    info_rect = info.get_rect(
        center=(GAME_SIZE[0] // 2, GAME_SIZE[1] // 2 + 35)
    )

    screen.blit(info, info_rect)

    pygame.display.flip()


def run_game(screen, clock, sounds, difficulty):
    """Main gameplay loop."""

    state = create_new_game(difficulty)
    renderer = Renderer(screen)

    player_direction = "down"
    ai_direction = "down"

    player_move_timer = 0.0
    ai_think_timer = 0.0

    running = True

    while running:

        dt = clock.tick(FPS) / 1000.0

        player_move_timer += dt
        ai_think_timer += dt

        # Events
        for event in pygame.event.get():

            if event.type == pygame.QUIT:
                return "quit"

            if event.type == pygame.KEYDOWN:

                if event.key == pygame.K_q:
                    return "quit"

                # Handle controls after the game ends
                if state.game_status != "RUNNING":

                    if event.key == pygame.K_r:
                        return "restart"

                    if event.key == pygame.K_ESCAPE:
                        return "menu"

                    continue

                if event.key == pygame.K_ESCAPE:
                    return "menu"

                # Player movement
                if event.key in DIRECTION_KEYS:

                    direction = DIRECTION_KEYS[event.key]

                    if player_move_timer >= PLAYER_MOVE_DELAY:

                        moved = move_player(
                            state.player,
                            direction,
                            state.board,
                            other_position=state.ai.position
                        )

                        if moved:

                            player_direction = RENDER_DIRECTIONS[direction]

                            check_exit_condition(state)

                        player_move_timer = 0.0

                # Player places a bomb
                elif event.key == pygame.K_SPACE:

                    bomb = place_bomb(state, state.player)

                    if bomb is not None:
                        sounds.play("bomb_place")

        # Update gameplay only while the game is running
        if state.game_status == "RUNNING":

            # AI decision-making
            if ai_think_timer >= AI_THINK_DELAY:

                ai_direction_result = execute_ai_action(state, sounds)

                if ai_direction_result:
                    ai_direction = RENDER_DIRECTIONS[ai_direction_result]

                # Reset timer after the AI makes a decision
                ai_think_timer = 0.0

            check_exit_condition(state)

            # Update bombs and explosions
            player_hearts_before = state.player.hearts
            ai_hearts_before = state.ai.hearts

            exploded_bombs = update_bombs(state)

            for bomb in exploded_bombs:

                renderer.add_explosion(bomb.explosion_cells)

                sounds.play("explosion")

                if bomb.destroyed_wood:
                    sounds.play("box_break")

            # Play damage sound if either character was hit
            if (
                state.player.hearts < player_hearts_before
                or state.ai.hearts < ai_hearts_before
            ):
                sounds.play("hurt")

            # Refresh combat status and exit condition
            update_game_status(state)
            check_exit_condition(state)

            # Update the displayed timer
            state.remaining_time = max(
                0.0,
                state.remaining_time - dt
            )

        # Render
        renderer.draw(
            state,
            player_direction=player_direction,
            ai_direction=ai_direction
        )

        if state.game_status != "RUNNING":

            draw_result(screen, state)
            continue

        pygame.display.flip()


def main():

    pygame.init()

    pygame.display.set_caption("Mister Bomber-B")

    clock = pygame.time.Clock()
    sounds = SoundManager()

    screen = pygame.display.set_mode(MENU_SIZE)

    try:

        while True:

            # Main menu
            sounds.play_music("menu")

            menu_result = show_menu(
                screen,
                clock,
                sounds
            )

            if menu_result == "quit":
                break

            if not isinstance(menu_result, tuple):
                continue

            action, menu_choice = menu_result

            if action != "start":
                continue

            difficulty = get_difficulty(menu_choice)

            # Switch from menu window to game window
            sounds.stop_music()

            screen = pygame.display.set_mode(GAME_SIZE)

            sounds.play_music("game")

            # Gameplay / restart loop
            while True:

                result = run_game(
                    screen,
                    clock,
                    sounds,
                    difficulty
                )

                if result == "restart":
                    continue

                if result == "quit":
                    return

                if result == "menu":
                    break

    finally:

        sounds.stop_music()
        pygame.quit()


if __name__ == "__main__":
    main()
