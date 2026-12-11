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
class AIPlan:
    mode: str = "APPROACH"
    target_wood: tuple = None
    bomb_position: tuple = None
    escape_position: tuple = None
    waiting_for_bomb: object = None
    planned_path: list = field(default_factory=list)
    position_history: list = field(default_factory=list)
    previous_ai_position: tuple = None
    last_ai_position: tuple = None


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
    ai_plan: AIPlan = field(default_factory=AIPlan)


def create_game_state(board, difficulty="HARD"):
    if difficulty not in ("HARD", "SUPER_HARD"):
        raise ValueError(
            f"Invalid difficulty: {difficulty}"
        )

    starting_hearts = (
        SUPER_HARD_HEARTS
        if difficulty == "SUPER_HARD"
        else NORMAL_HEARTS
    )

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

    return GameState(
        board=board,
        player=player,
        ai=ai,
        exit_position=EXIT_POSITION,
        difficulty=difficulty
    )
