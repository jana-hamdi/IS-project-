
from dataclasses import dataclass
import time

from .settings import BOMB_RANGE, STONE, WOOD, EMPTY, DIRECTIONS


@dataclass
class Bomb:
    position: tuple
    placed_time: float
    explosion_delay: float = 2.5
    exploded: bool = False
    damage_applied: bool = False
    owner: str = None

    def remaining_time(self, current_time=None):
        if current_time is None:
            current_time = time.time()

        elapsed_time = current_time - self.placed_time

        remaining = self.explosion_delay - elapsed_time

        return max(0.0, remaining)
    
    def should_explode(self, current_time=None):
        return self.remaining_time(current_time) == 0

    
    def get_explosion_cells(self, board):
        row, col = self.position

        affected_cells = [self.position]

        directions = DIRECTIONS.values()

        for dr, dc in directions:
            for distance in range(1, BOMB_RANGE + 1):
                new_row = row + dr * distance
                new_col = col + dc * distance

                if not (
                    0 <= new_row < len(board)
                    and 0 <= new_col < len(board[0])
                ):
                    break

                cell = board[new_row][new_col]

                if cell == STONE:
                    break

                affected_cells.append((new_row, new_col))

                if cell == WOOD:
                    break

        return affected_cells

    
    def explode(self, board, current_time=None):
        if self.exploded or not self.should_explode(current_time):
            return []

        affected_cells = self.get_explosion_cells(board)

        for row, col in affected_cells:
            if board[row][col] == WOOD:
                board[row][col] = EMPTY

        self.exploded = True

        return affected_cells

