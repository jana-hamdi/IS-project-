
import pytest

from src.ai.ai_controller import choose_ai_action
from src.board import create_board
from src.game_state import create_game_state


@pytest.fixture
def hard_state():
    board, validation = create_board(
        seed=42,
        difficulty="HARD"
    )
    assert validation["valid"]

    return create_game_state(board, "HARD")


@pytest.fixture
def super_hard_state():
    board, validation = create_board(
        seed=42,
        difficulty="SUPER_HARD"
    )
    assert validation["valid"]

    return create_game_state(board, "SUPER_HARD")


def test_hard_returns_valid_action(hard_state):
    action = choose_ai_action(hard_state)

    assert action.action_type in (
        "MOVE",
        "PLACE_BOMB",
        "WAIT"
    )


def test_super_hard_returns_valid_action(super_hard_state):
    action = choose_ai_action(super_hard_state)

    assert action.action_type in (
        "MOVE",
        "PLACE_BOMB",
        "WAIT"
    )


def test_finished_game_returns_wait(hard_state):
    hard_state.game_status = "PLAYER_WON"

    action = choose_ai_action(hard_state)

    assert action.action_type == "WAIT"
    assert action.decision == "GAME_NOT_RUNNING"


def test_dead_ai_returns_wait(hard_state):
    hard_state.ai.alive = False

    action = choose_ai_action(hard_state)

    assert action.action_type == "WAIT"


def test_ai_does_not_move_into_player(hard_state):
    action = choose_ai_action(hard_state)

    if action.action_type == "MOVE":
        assert action.target_pos != hard_state.player.position


def test_action_has_consistent_movement_direction(hard_state):
    action = choose_ai_action(hard_state)

    if action.action_type == "MOVE":
        assert action.direction in (
            "UP",
            "DOWN",
            "LEFT",
            "RIGHT"
        )
        assert action.target_pos is not None
