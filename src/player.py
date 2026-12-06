# player.py

from dataclasses import dataclass

from .settings import (
    EMPTY,
    EXIT,
    DIRECTIONS,
    NORMAL_HEARTS
)


@dataclass
class Player:

    name: str

    position: tuple

    hearts: int = NORMAL_HEARTS

    alive: bool = True


def is_walkable(position, board):
    """
    التحقق من إمكانية دخول خلية معينة.

    المسموح:
    EMPTY, EXIT

    الممنوع:
    STONE, WOOD
    """

    row, col = position

    # التأكد من إن المكان داخل حدود الخريطة
    if not (
        0 <= row < len(board)
        and 0 <= col < len(board[0])
    ):
        return False

    tile = board[row][col]

    return tile in (EMPTY, EXIT)


def move_player(
    player,
    direction,
    board,
    other_position=None
):
    """
    تحريك اللاعب خطوة واحدة.

    direction:
    UP, DOWN, LEFT, RIGHT

    other_position:
    مكان اللاعب الآخر لتجنب دخول نفس الخلية.

    ترجع True لو الحركة نجحت،
    وFalse لو الحركة غير ممكنة.
    """

    if not player.alive:
        return False

    if direction not in DIRECTIONS:
        return False

    dr, dc = DIRECTIONS[direction]

    current_row, current_col = player.position

    new_position = (
        current_row + dr,
        current_col + dc
    )

    # التأكد إن الخلية قابلة للحركة
    if not is_walkable(new_position, board):
        return False

    # منع دخول مكان الخصم
    if new_position == other_position:
        return False

    # تحديث مكان اللاعب
    player.position = new_position

    return True