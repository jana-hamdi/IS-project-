
"""Bomb placement and update management."""

import time

from .bomb import Bomb
from .combat import process_explosion
from .settings import WOOD


MAX_ACTIVE_BOMBS_PER_PLAYER = 3


def place_bomb(state, player, current_time=None):
    """Place a bomb for a player. Return Bomb or None."""

    if state.game_status != "RUNNING":
        return None

    if not player.alive:
        return None

    if player is not state.player and player is not state.ai:
        return None

    if current_time is None:
        current_time = time.time()

    active_bombs = [
        bomb for bomb in state.bombs
        if not bomb.exploded
    ]

    player_bomb_count = sum(
        1 for bomb in active_bombs
        if bomb.owner == player.name
    )

    if player_bomb_count >= MAX_ACTIVE_BOMBS_PER_PLAYER:
        return None

    if any(
        bomb.position == player.position
        for bomb in active_bombs
    ):
        return None

    bomb = Bomb(
        position=player.position,
        placed_time=current_time,
        owner=player.name
    )

    state.bombs.append(bomb)
    return bomb


def update_bombs(state, current_time=None):
    """
    Update bombs and apply explosion damage once.

    Returns bombs that exploded during this update.
    Each returned bomb also stores:
        explosion_cells
        destroyed_wood
    """

    if current_time is None:
        current_time = time.time()

    exploded_bombs = []

    for bomb in list(state.bombs):

        if bomb.exploded:
            state.bombs.remove(bomb)
            continue

        if not bomb.should_explode(current_time):
            continue

        # Remember wooden cells before the explosion destroys them.
        affected_cells = bomb.get_explosion_cells(state.board)

        destroyed_wood = [
            cell for cell in affected_cells
            if state.board[cell[0]][cell[1]] == WOOD
        ]

        # Execute the actual explosion.
        affected_cells = bomb.explode(
            state.board,
            current_time=current_time
        )

        if not affected_cells:
            continue

        # Keep visual/audio information on the returned bomb.
        bomb.explosion_cells = list(affected_cells)
        bomb.destroyed_wood = destroyed_wood

        # Apply damage and update game status.
        process_explosion(
            state,
            bomb,
            affected_cells
        )

        exploded_bombs.append(bomb)
        state.bombs.remove(bomb)

    return exploded_bombs


def get_active_bomb_count(state, player):
    """Return the number of active bombs owned by a player."""

    return sum(
        1
        for bomb in state.bombs
        if not bomb.exploded and bomb.owner == player.name
    )
