def apply_damage(player, damage=1):
    if not player.alive:
        return

    player.hearts = max(0, player.hearts - damage)

    if player.hearts == 0:
        player.alive = False


def update_game_status(state):
    if not state.player.alive and not state.ai.alive:
        state.game_status = "DRAW"

    elif not state.player.alive:
        state.game_status = "PLAYER_LOST"

    elif not state.ai.alive:
        state.game_status = "PLAYER_WON"


def process_explosion(state, bomb, affected_cells):
    if not bomb.exploded or bomb.damage_applied:
        return

    if state.player.position in affected_cells:
        apply_damage(state.player)

    if state.ai.position in affected_cells:
        apply_damage(state.ai)

    bomb.damage_applied = True

    update_game_status(state)