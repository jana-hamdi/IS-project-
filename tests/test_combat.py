from src.combat import apply_damage, process_explosion
from src.player import Player
from src.bomb import Bomb
from src.game_state import GameState
from src.settings import EMPTY


def create_test_state(player_hearts=3, ai_hearts=3):
    board = [[EMPTY for _ in range(11)] for _ in range(11)]

    player = Player(
        name="Player",
        position=(5, 6),
        hearts=player_hearts
    )

    ai = Player(
        name="AI",
        position=(9, 9),
        hearts=ai_hearts
    )

    return GameState(
        board=board,
        player=player,
        ai=ai,
        exit_position=(5, 5)
    )


def test_apply_damage_reduces_hearts():
    player = Player(name="Player", position=(1, 1), hearts=3)

    apply_damage(player)

    assert player.hearts == 2
    assert player.alive is True


def test_player_dies_when_hearts_reach_zero():
    player = Player(name="Player", position=(1, 1), hearts=1)

    apply_damage(player)

    assert player.hearts == 0
    assert player.alive is False


def test_dead_player_does_not_receive_damage():
    player = Player(name="Player", position=(1, 1), hearts=0, alive=False)

    apply_damage(player)

    assert player.hearts == 0
    assert player.alive is False


def test_process_explosion_damages_player():
    state = create_test_state()
    bomb = Bomb(position=(5, 5), placed_time=100)
    bomb.exploded = True

    process_explosion(state, bomb, [(5, 5), (5, 6)])

    assert state.player.hearts == 2
    assert state.ai.hearts == 3


def test_process_explosion_damages_both_players():
    state = create_test_state()
    state.ai.position = (5, 4)

    bomb = Bomb(position=(5, 5), placed_time=100)
    bomb.exploded = True

    process_explosion(state, bomb, [(5, 5), (5, 6), (5, 4)])

    assert state.player.hearts == 2
    assert state.ai.hearts == 2


def test_same_explosion_does_not_damage_twice():
    state = create_test_state()
    bomb = Bomb(position=(5, 5), placed_time=100)
    bomb.exploded = True

    affected_cells = [(5, 5), (5, 6)]

    process_explosion(state, bomb, affected_cells)
    process_explosion(state, bomb, affected_cells)

    assert state.player.hearts == 2


def test_player_loses_when_eliminated():
    state = create_test_state(player_hearts=1)
    bomb = Bomb(position=(5, 5), placed_time=100)
    bomb.exploded = True

    process_explosion(state, bomb, [(5, 6)])

    assert state.player.alive is False
    assert state.game_status == "PLAYER_LOST"


def test_player_wins_when_ai_is_eliminated():
    state = create_test_state(ai_hearts=1)
    state.ai.position = (5, 4)

    bomb = Bomb(position=(5, 5), placed_time=100)
    bomb.exploded = True

    process_explosion(state, bomb, [(5, 4)])

    assert state.ai.alive is False
    assert state.game_status == "PLAYER_WON"


def test_draw_when_both_are_eliminated():
    state = create_test_state(player_hearts=1, ai_hearts=1)
    state.ai.position = (5, 4)

    bomb = Bomb(position=(5, 5), placed_time=100)
    bomb.exploded = True

    process_explosion(state, bomb, [(5, 6), (5, 4)])

    assert state.player.alive is False
    assert state.ai.alive is False
    assert state.game_status == "DRAW"