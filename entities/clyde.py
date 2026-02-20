"""
clyde.py -- Clyde (Orange ghost): chases when far, scatters when close.

Clyde targets Pac-Man's tile when more than 8 tiles away (Euclidean
distance).  When 8 tiles or closer, he retreats to his scatter corner
in the bottom-left.
"""

from __future__ import annotations

from entities.ghost import Ghost, GhostMode
from world.pathfinding import euclidean_distance
from settings import (
    CLYDE_ORANGE,
    CLYDE_START_TILE,
    CLYDE_SCATTER_TARGET,
    Direction,
)


class Clyde(Ghost):
    """Orange ghost -- chases if >8 tiles from Pac-Man, else scatters."""

    def __init__(self) -> None:
        super().__init__(
            name="Clyde",
            color=CLYDE_ORANGE,
            start_col=CLYDE_START_TILE[0],
            start_row=CLYDE_START_TILE[1],
            scatter_corner=CLYDE_SCATTER_TARGET,
            start_mode=GhostMode.HOUSE,
            start_dir=Direction.UP,
        )

    def chase_target(self, pacman, blinky=None) -> tuple[int, int]:
        """Target Pac-Man if >8 tiles away, else own scatter corner."""
        my_col, my_row = self.tile
        pac_col, pac_row = pacman.tile
        dist = euclidean_distance(my_col, my_row, pac_col, pac_row)

        if dist > 8:
            return (pac_col, pac_row)
        return self.scatter_corner
