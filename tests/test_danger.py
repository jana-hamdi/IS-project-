
from src.game_state import create_game_state
from src.ai.danger import (
    get_danger_zones,
    is_ai_in_danger,
    find_escape_path,
    find_nearest_safe_place,
    can_escape
)
from src.bomb import Bomb


def create_board():
    return [
        [1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1],
        [1, 0, 0, 0, 0, 0, 0, 0, 0, 0, 1],
        [1, 0, 0, 0, 0, 0, 0, 0, 0, 0, 1],
        [1, 0, 0, 0, 0, 0, 0, 0, 0, 0, 1],
        [1, 0, 0, 0, 0, 0, 0, 0, 0, 0, 1],
        [1, 0, 0, 0, 0, 0, 0, 0, 0, 0, 1],
        [1, 0, 0, 0, 0, 0, 0, 0, 0, 0, 1],
        [1, 0, 0, 0, 0, 0, 0, 0, 0, 0, 1],
        [1, 0, 0, 0, 0, 0, 0, 0, 0, 0, 1],
        [1, 0, 0, 0, 0, 0, 0, 0, 0, 0, 1],
        [1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1]
    ]


def create_state():
    board = create_board()
    state = create_game_state(board)
    return state


def test_get_danger_zones():
    state = create_state()

    bomb = Bomb(
        position=(9, 7),
        placed_time=100,
        explosion_delay=2.5
    )

    state.bombs.append(bomb)

    zones = get_danger_zones(state)

    assert (9, 7) in zones
    assert (9, 9) in zones


def test_is_ai_in_danger():
    state = create_state()

    bomb = Bomb(
        position=(9, 7),
        placed_time=100,
        explosion_delay=2.5
    )

    state.bombs.append(bomb)

    assert is_ai_in_danger(state) is True


def test_is_ai_not_in_danger():
    state = create_state()

    bomb = Bomb(
        position=(1, 1),
        placed_time=100,
        explosion_delay=2.5
    )

    state.bombs.append(bomb)

    assert is_ai_in_danger(state) is False


def test_find_escape_path():
    state = create_state()

    bomb = Bomb(
        position=(9, 7),
        placed_time=100,
        explosion_delay=2.5
    )

    state.bombs.append(bomb)

    path = find_escape_path(state)

    assert path
    assert path[0] == state.ai.position
    assert path[-1] not in get_danger_zones(state)


def test_find_nearest_safe_place():
    state = create_state()

    bomb = Bomb(
        position=(9, 7),
        placed_time=100,
        explosion_delay=2.5
    )

    state.bombs.append(bomb)

    safe_place = find_nearest_safe_place(state)

    assert safe_place is not None
    assert safe_place not in get_danger_zones(state)


def test_can_escape_when_not_in_danger():
    state = create_state()

    assert can_escape(state) is True


def test_can_escape_when_time_is_insufficient():
    state = create_state()

    bomb = Bomb(
        position=(9, 7),
        placed_time=100,
        explosion_delay=2.5
    )

    state.bombs.append(bomb)

    assert can_escape(state, seconds_per_move=10) is False
