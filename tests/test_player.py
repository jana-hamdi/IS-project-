
import pytest

from src.player import Player, move_player
from src.settings import (
    EMPTY,
    STONE,
    WOOD,
    EXIT,
    PLAYER_START,
)


# Create a simple empty board for testing.
@pytest.fixture
def board():
    return [
        [EMPTY for _ in range(5)]
        for _ in range(5)
    ]


# Create a fresh player for each test.
@pytest.fixture
def player():
    return Player(
        name="Test Player",
        position=(2, 2)
    )


# 1. Test movement in all four directions.
@pytest.mark.parametrize(
    "direction, expected_position",
    [
        ("UP", (1, 2)),
        ("DOWN", (3, 2)),
        ("LEFT", (2, 1)),
        ("RIGHT", (2, 3)),
    ]
)
def test_move_in_all_directions(
    player,
    board,
    direction,
    expected_position
):
    result = move_player(
        player,
        direction,
        board
    )

    assert result is True
    assert player.position == expected_position


# 2. Test that the player cannot move into Stone.
def test_cannot_move_into_stone(player, board):
    board[1][2] = STONE

    result = move_player(
        player,
        "UP",
        board
    )

    assert result is False
    assert player.position == (2, 2)


# 3. Test that the player cannot move into Wood.
def test_cannot_move_into_wood(player, board):
    board[1][2] = WOOD

    result = move_player(
        player,
        "UP",
        board
    )

    assert result is False
    assert player.position == (2, 2)


# 4. Test that the player can move into the Exit.
def test_can_move_into_exit(player, board):
    board[1][2] = EXIT

    result = move_player(
        player,
        "UP",
        board
    )

    assert result is True
    assert player.position == (1, 2)


# 5. Test that the player cannot move outside the board.
@pytest.mark.parametrize(
    "position, direction",
    [
        ((0, 2), "UP"),
        ((4, 2), "DOWN"),
        ((2, 0), "LEFT"),
        ((2, 4), "RIGHT"),
    ]
)
def test_cannot_move_outside_board(
    position,
    direction,
    board
):
    player = Player(
        name="Test Player",
        position=position
    )

    result = move_player(
        player,
        direction,
        board
    )

    assert result is False
    assert player.position == position


# 6. Test that the player cannot enter the opponent's position.
def test_cannot_move_into_other_player(player, board):
    other_position = (1, 2)

    result = move_player(
        player,
        "UP",
        board,
        other_position=other_position
    )

    assert result is False
    assert player.position == (2, 2)


# 7. Test that a dead player cannot move.
def test_dead_player_cannot_move(player, board):
    player.alive = False

    result = move_player(
        player,
        "UP",
        board
    )

    assert result is False
    assert player.position == (2, 2)


# 8. Test that an invalid direction is rejected.
def test_invalid_direction(player, board):
    result = move_player(
        player,
        "DIAGONAL",
        board
    )

    assert result is False
    assert player.position == (2, 2)


# 9. Test that a blocked move does not change player position.
def test_failed_move_does_not_change_position(player, board):
    original_position = player.position

    board[1][2] = STONE

    result = move_player(
        player,
        "UP",
        board
    )

    assert result is False
    assert player.position == original_position


# 10. Test that the player can move from the actual spawn position.
def test_player_can_move_from_spawn(board):
    player = Player(
        name="Test Player",
        position=PLAYER_START
    )

    # Find an empty neighboring cell.
    row, col = PLAYER_START

    possible_moves = [
        ("UP", (row - 1, col)),
        ("DOWN", (row + 1, col)),
        ("LEFT", (row, col - 1)),
        ("RIGHT", (row, col + 1)),
    ]

    for direction, new_position in possible_moves:
        r, c = new_position

        if (
            0 <= r < len(board)
            and 0 <= c < len(board[0])
        ):
            result = move_player(
                player,
                direction,
                board
            )

            if result:
                assert player.position == new_position
                return

    pytest.fail("No valid neighboring cell found for the player.")
