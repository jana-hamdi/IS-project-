
import pytest

from src.settings import (
    BOARD_ROWS,
    BOARD_COLS,
    EMPTY,
    STONE,
    WOOD,
)
from src.game_state import create_game_state
from src.bomb_manager import (
    place_bomb,
    update_bombs,
    get_active_bomb_count,
)


@pytest.fixture
def game_state():
    board = [
        [EMPTY for _ in range(BOARD_COLS)]
        for _ in range(BOARD_ROWS)
    ]

    # Stone border
    for row in range(BOARD_ROWS):
        board[row][0] = STONE
        board[row][-1] = STONE

    for col in range(BOARD_COLS):
        board[0][col] = STONE
        board[-1][col] = STONE

    state = create_game_state(board)

    state.player.position = (1, 1)
    state.ai.position = (9, 9)

    return state


def test_place_bomb_successfully(game_state):
    bomb = place_bomb(
        game_state,
        game_state.player,
        current_time=100
    )

    assert bomb is not None
    assert bomb.position == (1, 1)
    assert bomb.owner == "Player"
    assert bomb in game_state.bombs


def test_cannot_place_more_than_three_active_bombs(game_state):
    player = game_state.player

    positions = [
        (1, 1),
        (1, 2),
        (1, 3),
        (1, 4),
    ]

    for position in positions[:3]:
        player.position = position

        bomb = place_bomb(
            game_state,
            player,
            current_time=100
        )

        assert bomb is not None

    player.position = positions[3]

    bomb = place_bomb(
        game_state,
        player,
        current_time=100
    )

    assert bomb is None
    assert get_active_bomb_count(game_state, player) == 3


def test_player_and_ai_have_separate_bomb_limits(game_state):
    player = game_state.player
    ai = game_state.ai

    for position in [(1, 1), (1, 2), (1, 3)]:
        player.position = position
        assert place_bomb(game_state, player, 100) is not None

    for position in [(9, 9), (9, 8), (9, 7)]:
        ai.position = position
        assert place_bomb(game_state, ai, 100) is not None

    assert get_active_bomb_count(game_state, player) == 3
    assert get_active_bomb_count(game_state, ai) == 3


def test_cannot_place_two_bombs_in_same_cell(game_state):
    player = game_state.player

    first = place_bomb(game_state, player, 100)
    second = place_bomb(game_state, player, 100)

    assert first is not None
    assert second is None


def test_bomb_does_not_explode_before_timer(game_state):
    bomb = place_bomb(
        game_state,
        game_state.player,
        current_time=100
    )

    exploded = update_bombs(
        game_state,
        current_time=102.4
    )

    assert exploded == []
    assert bomb in game_state.bombs
    assert not bomb.exploded


def test_bomb_explodes_after_timer(game_state):
    bomb = place_bomb(
        game_state,
        game_state.player,
        current_time=100
    )

    exploded = update_bombs(
        game_state,
        current_time=102.5
    )

    assert bomb in exploded
    assert bomb.exploded
    assert bomb not in game_state.bombs


def test_explosion_destroys_wood(game_state):
    game_state.board[5][6] = WOOD
    game_state.board[5][7] = WOOD

    game_state.ai.position = (9, 9)

    bomb = place_bomb(
        game_state,
        game_state.ai,
        current_time=100
    )

    bomb.position = (5, 5)

    update_bombs(game_state, current_time=102.5)

    # First Wood crate is destroyed.
    assert game_state.board[5][6] == EMPTY

    # The first Wood crate absorbs the blast.
    assert game_state.board[5][7] == WOOD


def test_explosion_applies_damage_once(game_state):
    game_state.player.position = (5, 5)
    game_state.ai.position = (9, 9)

    bomb = place_bomb(
        game_state,
        game_state.ai,
        current_time=100
    )

    bomb.position = (5, 4)

    starting_hearts = game_state.player.hearts

    update_bombs(game_state, current_time=102.5)

    assert game_state.player.hearts == starting_hearts - 1

    # Updating again must not apply damage a second time.
    update_bombs(game_state, current_time=103)

    assert game_state.player.hearts == starting_hearts - 1
    assert bomb not in game_state.bombs


def test_explosion_updates_game_status(game_state):
    game_state.player.position = (5, 5)
    game_state.player.hearts = 1
    game_state.ai.position = (9, 9)

    bomb = place_bomb(
        game_state,
        game_state.ai,
        current_time=100
    )

    bomb.position = (5, 4)

    update_bombs(game_state, current_time=102.5)

    assert not game_state.player.alive
    assert game_state.game_status == "PLAYER_LOST"
