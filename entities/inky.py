"""
inky.py -- Inky (Cyan ghost): uses Blinky-relative vector targeting.

The target is calculated by taking a point 2 tiles ahead of Pac-Man,
computing the vector from Blinky's position to that point, and doubling
it.  Includes the UP overflow bug on the intermediate "2 ahead" point.
"""

from __future__ import annotations

from entities.ghost import Ghost, GhostMode
from settings import (
    INKY_CYAN,
    INKY_START_TILE,
    INKY_SCATTER_TARGET,
    Direction,
    DIRECTION_VECTORS,
)


class Inky(Ghost):
    """Cyan ghost -- uses vector from Blinky through 2-ahead-of-Pac-Man, doubled."""

    def __init__(self) -> None:
        super().__init__(
            name="Inky",
            color=INKY_CYAN,
            start_col=INKY_START_TILE[0],
            start_row=INKY_START_TILE[1],
            scatter_corner=INKY_SCATTER_TARGET,
            start_mode=GhostMode.HOUSE,
            start_dir=Direction.UP,
        )

    def chase_target(self, pacman, blinky=None) -> tuple[int, int]:
        """Vector from Blinky through 2 tiles ahead of Pac-Man, doubled.

        Args:
            pacman: PacMan entity for position and direction.
            blinky: Blinky ghost instance for position.  Falls back to the
                     intermediate point alone if not provided.

        Returns:
            Target tile as (col, row).
        """
        pac_col, pac_row = pacman.tile
        dx, dy = DIRECTION_VECTORS[pacman.direction]

        # 2 tiles ahead of Pac-Man (with UP overflow bug)
        ahead_col = pac_col + dx * 2
        ahead_row = pac_row + dy * 2
        if pacman.direction == Direction.UP:
            ahead_col -= 2  # UP overflow bug

        if blinky is None:
            return (ahead_col, ahead_row)

        blinky_col, blinky_row = blinky.tile

        # Double the vector from Blinky to the intermediate point
        target_col = ahead_col + (ahead_col - blinky_col)
        target_row = ahead_row + (ahead_row - blinky_row)

        return (target_col, target_row)
