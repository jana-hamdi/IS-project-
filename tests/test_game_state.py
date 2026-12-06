
import pytest

from src.game_state import GameState, create_game_state

from src.settings import (
    PLAYER_START,
    AI_START,
    EXIT_POSITION,
    NORMAL_HEARTS,
    SUPER_HARD_HEARTS,
    EMPTY,
)


@pytest.fixture
def board():
    return [
        [EMPTY for _ in range(11)]
        for _ in range(11)
    ]


# 1. Test that a GameState is created.
def test_create_game_state(board):
    state = create_game_state(board)

    assert isinstance(state, GameState)


# 2. Test player initialization.
def test_player_initialization(board):
    state = create_game_state(board)

    assert state.player.name == "Player"
    assert state.player.position == PLAYER_START
    assert state.player.alive is True


# 3. Test AI initialization.
def test_ai_initialization(board):
    state = create_game_state(board)

    assert state.ai.name == "AI"
    assert state.ai.position == AI_START
    assert state.ai.alive is True


# 4. Test Exit position.
def test_exit_position(board):
    state = create_game_state(board)

    assert state.exit_position == EXIT_POSITION


# 5. Test HARD difficulty hearts.
def test_hard_starting_hearts(board):
    state = create_game_state(
        board,
        difficulty="HARD"
    )

    assert state.player.hearts == NORMAL_HEARTS
    assert state.ai.hearts == NORMAL_HEARTS


# 6. Test SUPER HARD difficulty hearts.
def test_super_hard_starting_hearts(board):
    state = create_game_state(
        board,
        difficulty="SUPER_HARD"
    )

    assert state.player.hearts == SUPER_HARD_HEARTS
    assert state.ai.hearts == SUPER_HARD_HEARTS


# 7. Test that the selected difficulty is stored.
@pytest.mark.parametrize(
    "difficulty",
    ["HARD", "SUPER_HARD"]
)
def test_difficulty_is_stored(board, difficulty):
    state = create_game_state(
        board,
        difficulty=difficulty
    )

    assert state.difficulty == difficulty


# 8. Test default game values.
def test_default_game_values(board):
    state = create_game_state(board)

    assert state.remaining_time == 180.0
    assert state.bombs == []
    assert state.game_status == "RUNNING"


# 9. Test that the original board is assigned.
def test_board_is_assigned(board):
    state = create_game_state(board)

    assert state.board is board


# 10. Test that invalid difficulty raises ValueError.
@pytest.mark.parametrize(
    "difficulty",
    ["EASY", "MEDIUM", "IMPOSSIBLE", "", None]
)
def test_invalid_difficulty(board, difficulty):
    with pytest.raises(ValueError):
        create_game_state(
            board,
            difficulty=difficulty
        )


# 11. Test that different game states have independent bomb lists.
def test_game_states_have_independent_bomb_lists(board):
    state1 = create_game_state(board)
    state2 = create_game_state(board)

    state1.bombs.append("test_bomb")

    assert state1.bombs == ["test_bomb"]
    assert state2.bombs == []
