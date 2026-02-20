"""
pinky.py -- Pinky (Pink ghost): targets 4 tiles ahead of Pac-Man.

Includes the original arcade's UP overflow bug: when Pac-Man faces up,
the target is 4 tiles up AND 4 tiles to the left.
"""

from __future__ import annotations

from entities.ghost import Ghost, GhostMode
from settings import (
    PINKY_PINK,
    PINKY_START_TILE,
    PINKY_SCATTER_TARGET,
    Direction,
    DIRECTION_VECTORS,
)


class Pinky(Ghost):
    """Pink ghost -- targets 4 tiles ahead of Pac-Man (with UP overflow bug)."""

    def __init__(self) -> None:
        super().__init__(
            name="Pinky",
            color=PINKY_PINK,
            start_col=PINKY_START_TILE[0],
            start_row=PINKY_START_TILE[1],
            scatter_corner=PINKY_SCATTER_TARGET,
            start_mode=GhostMode.HOUSE,
            start_dir=Direction.DOWN,
        )

    def chase_target(self, pacman, blinky=None) -> tuple[int, int]:
        """4 tiles ahead of Pac-Man.  UP overflow: also 4 left when facing up."""
        col, row = pacman.tile
        dx, dy = DIRECTION_VECTORS[pacman.direction]
        target_col = col + dx * 4
        target_row = row + dy * 4

        # UP overflow bug: when Pac-Man faces up, also shift 4 tiles left
        if pacman.direction == Direction.UP:
            target_col -= 4

        return (target_col, target_row)
