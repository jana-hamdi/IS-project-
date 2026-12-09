
import pytest

from src.bomb import Bomb
from src.settings import EMPTY, STONE, WOOD


def test_bomb_initial_values():
    bomb = Bomb(position=(2, 3), placed_time=100)

    assert bomb.position == (2, 3)
    assert bomb.placed_time == 100
    assert bomb.explosion_delay == 2.5
    assert bomb.exploded is False
    assert bomb.damage_applied is False


def test_remaining_time():
    bomb = Bomb(position=(2, 3), placed_time=100)

    assert bomb.remaining_time(102) == 0.5
    assert bomb.remaining_time(102.5) == 0
    assert bomb.remaining_time(103) == 0


def test_should_explode():
    bomb = Bomb(position=(2, 3), placed_time=100)

    assert bomb.should_explode(102) is False
    assert bomb.should_explode(102.5) is True
    assert bomb.should_explode(103) is True


def test_explosion_range():
    board = [[EMPTY for _ in range(11)] for _ in range(11)]
    bomb = Bomb(position=(5, 5), placed_time=100)

    cells = bomb.get_explosion_cells(board)

    assert len(cells) == 13

    assert (5, 5) in cells
    assert (4, 5) in cells
    assert (3, 5) in cells
    assert (2, 5) in cells

    assert (6, 5) in cells
    assert (7, 5) in cells
    assert (8, 5) in cells

    assert (5, 4) in cells
    assert (5, 3) in cells
    assert (5, 2) in cells

    assert (5, 6) in cells
    assert (5, 7) in cells
    assert (5, 8) in cells


def test_stone_blocks_explosion():
    board = [[EMPTY for _ in range(11)] for _ in range(11)]
    board[5][7] = STONE

    bomb = Bomb(position=(5, 5), placed_time=100)

    cells = bomb.get_explosion_cells(board)

    assert (5, 6) in cells
    assert (5, 7) not in cells
    assert (5, 8) not in cells


def test_wood_blocks_explosion():
    board = [[EMPTY for _ in range(11)] for _ in range(11)]
    board[5][7] = WOOD

    bomb = Bomb(position=(5, 5), placed_time=100)

    cells = bomb.get_explosion_cells(board)

    assert (5, 6) in cells
    assert (5, 7) in cells
    assert (5, 8) not in cells


def test_explode_destroys_wood():
    board = [[EMPTY for _ in range(11)] for _ in range(11)]
    board[5][6] = WOOD
    board[5][8] = STONE

    bomb = Bomb(position=(5, 5), placed_time=100)

    cells = bomb.explode(board, current_time=102.5)

    assert bomb.exploded is True
    assert board[5][6] == EMPTY
    assert board[5][8] == STONE
    assert (5, 6) in cells


def test_bomb_cannot_explode_twice():
    board = [[EMPTY for _ in range(11)] for _ in range(11)]

    bomb = Bomb(position=(5, 5), placed_time=100)

    first_explosion = bomb.explode(board, current_time=102.5)
    second_explosion = bomb.explode(board, current_time=105)

    assert len(first_explosion) > 0
    assert second_explosion == []
    assert bomb.exploded is True
