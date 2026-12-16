"""Unit tests for Member 5: Minimax & Alpha-Beta Pruning."""

import pytest

from src.ai.minimax import (
    ACTION_MOVE,
    ACTION_PLACE_BOMB,
    DECISION_ATTACK,
    DECISION_CLEAR_OBSTACLE,
    DECISION_ESCAPE,
    DECISION_MOVE_TO_EXIT,
    BombSnapshot,
    alpha_beta,
    build_search_state,
    choose_best_decision,
    compute_blast_cells,
    evaluate_state,
    minimax,
)
from src.game_state import create_game_state
from src.settings import BOARD_COLS, BOARD_ROWS, EMPTY, EXIT, STONE, WOOD


def make_bordered_board(rows=7, cols=7):
    """Create a small bordered test board with Stone outer walls."""
    board = [[EMPTY for _ in range(cols)] for _ in range(rows)]
    for r in range(rows):
        board[r][0] = STONE
        board[r][cols - 1] = STONE
    for c in range(cols):
        board[0][c] = STONE
        board[rows - 1][c] = STONE
    return board


# ---------------------------------------------------------------------------
# 1. Simple decision-making & navigation
# ---------------------------------------------------------------------------

def test_simple_move_toward_exit():
    board = make_bordered_board(7, 7)
    board[3][3] = EXIT

    result = choose_best_decision(
        board=board,
        ai_pos=(3, 5),
        player_pos=(1, 1),
        exit_pos=(3, 3),
        ai_hearts=1,
        player_hearts=1,
        depth=3,
    )

    assert result.decision == DECISION_MOVE_TO_EXIT
    assert result.place_bomb is False
    assert result.next_position == (3, 4)


def test_immediate_win_at_adjacent_exit():
    board = make_bordered_board(7, 7)
    board[3][3] = EXIT

    # Even with player nearby, winning immediately on Exit must take priority.
    result = choose_best_decision(
        board=board,
        ai_pos=(3, 4),
        player_pos=(2, 4),
        exit_pos=(3, 3),
        ai_hearts=1,
        player_hearts=1,
        depth=3,
    )

    assert result.next_position == (3, 3)
    assert result.place_bomb is False
    assert result.score >= 95_000.0


def test_reroutes_around_stone_wall_to_exit():
    board = make_bordered_board(7, 7)
    board[3][3] = EXIT
    # Wall blocking direct horizontal line from (3, 5) to (3, 3)
    board[2][4] = STONE
    board[3][4] = STONE

    result = choose_best_decision(
        board=board,
        ai_pos=(3, 5),
        player_pos=(1, 1),
        exit_pos=(3, 3),
        depth=3,
    )

    assert result.place_bomb is False
    assert result.next_position == (4, 5)


def test_places_bomb_to_clear_wood_blocking_exit():
    board = make_bordered_board(7, 7)
    board[3][3] = EXIT
    # Surround Exit with Stone except one Wood entrance at (3, 4)
    board[2][3] = STONE
    board[4][3] = STONE
    board[3][2] = STONE
    board[3][4] = WOOD

    result = choose_best_decision(
        board=board,
        ai_pos=(3, 5),
        player_pos=(1, 1),
        exit_pos=(3, 3),
        ai_hearts=1,
        player_hearts=1,
        depth=3,
    )

    assert result.place_bomb is True
    assert result.decision == DECISION_CLEAR_OBSTACLE
    assert result.next_position == (3, 5)


# ---------------------------------------------------------------------------
# 2. Avoiding certain loss when an alternative exists
# ---------------------------------------------------------------------------

def test_avoids_active_explosion_when_safe_move_exists():
    board = make_bordered_board(7, 7)
    board[1][3] = EXIT
    # Stepping UP to (2, 3) leads into an active explosion; LEFT (3, 2) is safe.
    active_explosion = [{(2, 3), (2, 4)}]

    result = choose_best_decision(
        board=board,
        ai_pos=(3, 3),
        player_pos=(5, 5),
        exit_pos=(1, 3),
        ai_hearts=1,
        player_hearts=1,
        explosions=active_explosion,
        depth=3,
    )

    assert result.next_position != (2, 3)
    assert result.next_position not in {(2, 3), (2, 4)}


def test_avoids_imminent_fatal_bomb_blast_in_corridor():
    board = make_bordered_board(7, 7)
    board[3][1] = EXIT
    # Bomb at (3, 2) about to detonate (timer=0.4s -> fuse_turns=1)
    # Moving to (3, 3) is inside blast; moving DOWN to (4, 4) is outside blast.
    board[2][4] = STONE
    bombs = [BombSnapshot(position=(3, 2), owner="Player", timer=0.4, fuse_turns=1)]

    result = choose_best_decision(
        board=board,
        ai_pos=(3, 4),
        player_pos=(1, 1),
        exit_pos=(3, 1),
        ai_hearts=1,
        player_hearts=1,
        bombs=bombs,
        depth=3,
    )

    assert result.next_position == (4, 4)
    assert result.decision == DECISION_ESCAPE


def test_avoids_suicidal_bomb_in_dead_end():
    board = make_bordered_board(7, 7)
    board[5][5] = EXIT
    # Corridor dead end at (1, 1): (1, 2) has player, (2, 1) is Stone.
    # Placing a bomb at (1, 1) leaves zero escape because player blocks (1, 2).
    board[2][1] = STONE
    board[2][2] = STONE

    result = choose_best_decision(
        board=board,
        ai_pos=(1, 1),
        player_pos=(1, 2),
        exit_pos=(5, 5),
        ai_hearts=1,
        player_hearts=1,
        depth=3,
    )

    assert result.place_bomb is False


# ---------------------------------------------------------------------------
# 3. Escaping danger
# ---------------------------------------------------------------------------

def test_escapes_own_or_enemy_bomb_danger():
    board = make_bordered_board(7, 7)
    board[5][5] = EXIT
    # AI is standing right on an active bomb at (3, 3)
    bombs = [BombSnapshot(position=(3, 3), owner="AI", timer=1.0, fuse_turns=2)]

    result = choose_best_decision(
        board=board,
        ai_pos=(3, 3),
        player_pos=(1, 1),
        exit_pos=(5, 5),
        ai_hearts=1,
        player_hearts=1,
        bombs=bombs,
        depth=3,
    )

    assert result.decision == DECISION_ESCAPE
    assert result.next_position != (3, 3)
    assert result.place_bomb is False


def test_stone_wall_protects_from_blast_during_escape():
    board = make_bordered_board(7, 7)
    board[5][5] = EXIT
    # Bomb at (3, 3). Stone at (2, 3) blocks upward blast, while (3, 4) is in blast.
    # Wait: AI is at (2, 2). If Stone is at (2, 3), (2, 2) is safe, whereas if bomb is at (2, 2)
    # and Stone is at (2, 3), moving to (3, 2) is in blast, moving to (1, 2) is in blast.
    # Instead: AI at (3, 4), bomb at (3, 3), Stone at (2, 4) -> wait:
    # AI at (3, 4), bomb at (3, 2) hits (3, 3), (3, 4), (3, 5).
    # Stone at (2, 3) shields (2, 4) from nothing, wait: bomb at (3, 3), Stone at (2, 3) shields (1, 3).
    # Let AI be at (3, 4), bomb at (3, 3), Stone at (4, 3): (2, 4) is safe!
    board[4][3] = STONE
    bombs = [BombSnapshot(position=(3, 3), owner="Player", timer=0.9, fuse_turns=2)]

    blast = compute_blast_cells(board, (3, 3))
    assert (4, 4) not in blast
    assert (2, 4) not in blast
    assert (5, 3) not in blast  # Stone at (4, 3) blocked the blast downward
    assert (3, 4) in blast

    result = choose_best_decision(
        board=board,
        ai_pos=(3, 4),
        player_pos=(1, 1),
        exit_pos=(5, 5),
        ai_hearts=1,
        player_hearts=1,
        bombs=bombs,
        depth=3,
    )

    assert result.decision == DECISION_ESCAPE
    assert result.next_position not in blast


# ---------------------------------------------------------------------------
# 4. Attack opportunities & survival priority
# ---------------------------------------------------------------------------

def test_chooses_attack_when_player_is_trapped_in_blast_range():
    board = make_bordered_board(7, 7)
    board[1][1] = EXIT
    # Player at (5, 5) is in a dead-end corner pocket: (4, 5)=STONE, (5, 4) open,
    # Wait: make (4, 5)=STONE, (6, 5)=STONE (border), (5, 6)=STONE (border),
    # and (4, 4)=STONE so Player at (5, 5) can only step to (5, 4).
    board[4][5] = STONE
    board[4][4] = STONE
    # AI at (5, 3) has safe escape UP to (4, 3), and bomb at (5, 3) hits (5, 4) & (5, 5)!
    result = choose_best_decision(
        board=board,
        ai_pos=(5, 3),
        player_pos=(5, 5),
        exit_pos=(1, 1),
        ai_hearts=1,
        player_hearts=1,
        depth=3,
    )

    assert result.place_bomb is True
    assert result.decision == DECISION_ATTACK
    assert result.action.action_type == ACTION_PLACE_BOMB


def test_survival_and_winning_outweigh_merely_approaching_player():
    board = make_bordered_board(11, 11)
    board[5][5] = EXIT

    state_near_exit = build_search_state(
        board=board,
        ai_pos=(5, 5),
        player_pos=(9, 9),
        exit_pos=(5, 5),
        ai_hearts=1,
        player_hearts=1,
    )
    state_chasing_player = build_search_state(
        board=board,
        ai_pos=(8, 9),
        player_pos=(9, 9),
        exit_pos=(5, 5),
        ai_hearts=1,
        player_hearts=1,
    )
    state_dead = build_search_state(
        board=board,
        ai_pos=(8, 9),
        player_pos=(9, 9),
        exit_pos=(5, 5),
        ai_hearts=0,
        player_hearts=1,
    )

    assert evaluate_state(state_near_exit) > evaluate_state(state_chasing_player)
    assert evaluate_state(state_chasing_player) > evaluate_state(state_dead)


# ---------------------------------------------------------------------------
# 5. Alpha-Beta Pruning equivalence with Minimax
# ---------------------------------------------------------------------------

@pytest.mark.parametrize("depth", [1, 2, 3])
def test_alpha_beta_matches_minimax_on_varied_states(depth):
    # Case A: Open board with Exit and opponent
    board_a = make_bordered_board(7, 7)
    board_a[3][3] = EXIT
    state_a = build_search_state(
        board=board_a,
        ai_pos=(5, 5),
        player_pos=(1, 2),
        exit_pos=(3, 3),
        ai_hearts=1,
        player_hearts=1,
    )

    # Case B: Active bomb requiring escape
    board_b = make_bordered_board(7, 7)
    board_b[3][3] = EXIT
    board_b[2][4] = STONE
    state_b = build_search_state(
        board=board_b,
        ai_pos=(4, 4),
        player_pos=(1, 1),
        exit_pos=(3, 3),
        ai_hearts=1,
        player_hearts=1,
        bombs=[BombSnapshot(position=(4, 3), owner="Player", timer=1.1, fuse_turns=2)],
    )

    # Case C: Tactical attack opportunity with Wood crates
    board_c = make_bordered_board(7, 7)
    board_c[1][1] = EXIT
    board_c[2][2] = WOOD
    board_c[4][4] = STONE
    state_c = build_search_state(
        board=board_c,
        ai_pos=(4, 3),
        player_pos=(4, 5),
        exit_pos=(1, 1),
        ai_hearts=1,
        player_hearts=1,
    )

    for state in (state_a, state_b, state_c):
        mm = minimax(state, depth=depth)
        ab = alpha_beta(state, depth=depth)

        assert ab.score == mm.score
        assert ab.action == mm.action
        assert ab.decision == mm.decision
        assert ab.next_position == mm.next_position
        assert ab.place_bomb == mm.place_bomb
        assert ab.nodes_explored <= mm.nodes_explored

    # At depth >= 2, Alpha-Beta must strictly prune branches on non-trivial trees.
    if depth >= 2:
        mm_a = minimax(state_a, depth=depth)
        ab_a = alpha_beta(state_a, depth=depth)
        assert ab_a.nodes_explored < mm_a.nodes_explored


# ---------------------------------------------------------------------------
# 6. Depth Limit effect on performance and validation
# ---------------------------------------------------------------------------

def test_depth_limit_controls_explored_nodes_and_runtime():
    board = make_bordered_board(7, 7)
    board[3][3] = EXIT
    state = build_search_state(
        board=board,
        ai_pos=(5, 5),
        player_pos=(1, 1),
        exit_pos=(3, 3),
        ai_hearts=1,
        player_hearts=1,
    )

    r1 = alpha_beta(state, depth=1)
    r2 = alpha_beta(state, depth=2)
    r3 = alpha_beta(state, depth=3)
    r4 = alpha_beta(state, depth=4)

    assert r1.nodes_explored < r2.nodes_explored < r3.nodes_explored < r4.nodes_explored
    assert r1.depth_reached == 1
    assert r4.depth_reached == 4
    # Alpha-Beta at depth 4 should complete well under 1 second on 7x7 / 11x11.
    assert r4.elapsed_ms < 1000.0


def test_max_depth_cap_and_invalid_depth():
    board = make_bordered_board(7, 7)
    board[3][3] = EXIT

    capped = choose_best_decision(
        board=board,
        ai_pos=(5, 5),
        player_pos=(1, 1),
        exit_pos=(3, 3),
        depth=10,
        max_depth=3,
    )
    assert capped.depth_reached == 3

    with pytest.raises(ValueError):
        choose_best_decision(
            board=board,
            ai_pos=(5, 5),
            player_pos=(1, 1),
            exit_pos=(3, 3),
            depth=-1,
        )


# ---------------------------------------------------------------------------
# 7. Integration with GameState and flexible bomb inputs
# ---------------------------------------------------------------------------

def test_integration_with_game_state_and_heterogeneous_bombs():
    board = make_bordered_board(11, 11)
    board[5][5] = EXIT
    state = create_game_state(board, difficulty="SUPER_HARD")
    # Simulate an enemy bomb placed right next to AI at (9, 8)
    state.bombs.append({"pos": (9, 8), "remaining_time": 0.5, "owner": "Player"})

    result = choose_best_decision(state, depth=3)

    assert result.decision == DECISION_ESCAPE
    assert result.next_position != (9, 8)
    assert result.next_position not in compute_blast_cells(board, (9, 8))
    assert result.action.action_type == ACTION_MOVE


def test_blast_cells_stop_at_stone_and_absorb_at_wood():
    board = make_bordered_board(9, 9)
    board[4][2] = STONE
    board[4][6] = WOOD

    blast = compute_blast_cells(board, (4, 4), blast_range=3)

    # Left: stops before STONE at (4, 2)
    assert (4, 3) in blast
    assert (4, 2) not in blast
    assert (4, 1) not in blast
    # Right: includes WOOD at (4, 6), stops there (does not reach (4, 7))
    assert (4, 5) in blast
    assert (4, 6) in blast
    assert (4, 7) not in blast


def test_runs_fast_on_generated_super_hard_board():
    from src.board import create_board

    board, _ = create_board(seed=42, difficulty="SUPER_HARD")
    state = create_game_state(board, difficulty="SUPER_HARD")

    result = choose_best_decision(state, depth=3)

    assert result.action is not None
    assert result.next_position != state.player.position
    assert result.elapsed_ms < 500.0
