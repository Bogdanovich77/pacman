"""
blinky.py -- Blinky (Red ghost): direct chase + Cruise Elroy acceleration.

Blinky always targets Pac-Man's current tile in chase mode.  When the
remaining pellet count drops below the Cruise Elroy thresholds, Blinky
speeds up and ignores scatter mode (uses chase target instead).
"""

from __future__ import annotations

from entities.ghost import Ghost, GhostMode
from settings import (
    BLINKY_RED,
    BLINKY_START_TILE,
    BLINKY_SCATTER_TARGET,
    BASE_SPEED,
    Direction,
    CRUISE_ELROY_TABLE,
    get_cruise_elroy_bracket,
)


class Blinky(Ghost):
    """Red ghost -- direct chase.  Also has Cruise Elroy acceleration."""

    def __init__(self) -> None:
        super().__init__(
            name="Blinky",
            color=BLINKY_RED,
            start_col=BLINKY_START_TILE[0],
            start_row=BLINKY_START_TILE[1],
            scatter_corner=BLINKY_SCATTER_TARGET,
            start_mode=GhostMode.SCATTER,   # Blinky starts outside the house
            start_dir=Direction.LEFT,
        )
        self.elroy_level: int = 0          # 0=off, 1=first tier, 2=second tier
        self.elroy_suspended: bool = False

    # ------------------------------------------------------------------
    # Targeting
    # ------------------------------------------------------------------

    def chase_target(self, pacman, blinky=None) -> tuple[int, int]:
        """Target Pac-Man's current tile directly."""
        return pacman.tile

    # ------------------------------------------------------------------
    # Cruise Elroy
    # ------------------------------------------------------------------

    def update_elroy(self, pellets_remaining: int, level: int) -> None:
        """Update Cruise Elroy state based on remaining pellets.

        Args:
            pellets_remaining: Number of pellets left in the maze.
            level: Current game level (1-based).
        """
        if self.elroy_suspended:
            self.elroy_level = 0
            return

        bracket = get_cruise_elroy_bracket(level)
        elroy1_dots, _elroy1_speed, elroy2_dots, _elroy2_speed = (
            CRUISE_ELROY_TABLE[bracket]
        )

        if pellets_remaining <= elroy2_dots:
            self.elroy_level = 2
        elif pellets_remaining <= elroy1_dots:
            self.elroy_level = 1
        else:
            self.elroy_level = 0

    # ------------------------------------------------------------------
    # Speed override
    # ------------------------------------------------------------------

    def _get_speed(self, maze) -> float:
        """Override to apply Cruise Elroy speed boost when active."""
        if self.elroy_level > 0 and self.mode in (
            GhostMode.SCATTER,
            GhostMode.CHASE,
        ):
            bracket = get_cruise_elroy_bracket(self.level)
            elroy_data = CRUISE_ELROY_TABLE[bracket]
            if self.elroy_level == 2:
                return BASE_SPEED * elroy_data[3]   # elroy2_speed_pct
            return BASE_SPEED * elroy_data[1]        # elroy1_speed_pct
        return super()._get_speed(maze)

    # ------------------------------------------------------------------
    # Target override (Elroy ignores scatter)
    # ------------------------------------------------------------------

    def get_target(self, pacman, blinky=None) -> tuple[int, int] | None:
        """When Cruise Elroy is active, always use chase target even in scatter."""
        if self.elroy_level > 0 and self.mode == GhostMode.SCATTER:
            return self.chase_target(pacman)
        return super().get_target(pacman, blinky)

    # ------------------------------------------------------------------
    # Reset override
    # ------------------------------------------------------------------

    def reset(self) -> None:
        """Reset Blinky, including Cruise Elroy state."""
        super().reset()
        self.elroy_level = 0
        # Note: elroy_suspended is NOT cleared here -- it is managed externally
        # (cleared when Clyde exits the ghost house after a life loss).
