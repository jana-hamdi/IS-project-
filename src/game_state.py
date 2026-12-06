# game_state.py

from dataclasses import dataclass, field

from .player import Player

from .settings import (
    PLAYER_START,
    AI_START,
    EXIT_POSITION,
    NORMAL_HEARTS,
    SUPER_HARD_HEARTS
)


@dataclass
class GameState:

    board: list

    player: Player

    ai: Player

    exit_position: tuple

    difficulty: str = "HARD"

    remaining_time: float = 180.0

    bombs: list = field(default_factory=list)

    game_status: str = "RUNNING"


def create_game_state(
    board,
    difficulty="HARD"
):
    """
    إنشاء حالة اللعبة الأساسية.
    """

    if difficulty not in ("HARD", "SUPER_HARD"):
        raise ValueError("Invalid difficulty level.")

    if difficulty == "SUPER_HARD":
        starting_hearts = SUPER_HARD_HEARTS
    else:
        starting_hearts = NORMAL_HEARTS

    player = Player(
        name="Player",
        position=PLAYER_START,
        hearts=starting_hearts
    )

    ai = Player(
        name="AI",
        position=AI_START,
        hearts=starting_hearts
    )

    state = GameState(
        board=board,
        player=player,
        ai=ai,
        exit_position=EXIT_POSITION,
        difficulty=difficulty
    )

    return state