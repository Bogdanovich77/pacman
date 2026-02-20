"""
ghost_house.py -- Ghost house release manager.

Manages when ghosts exit the ghost house using three mechanisms:
1. Personal dot counters (normal play): each ghost has a threshold of dots
   Pac-Man must eat before it can exit.  Only the next ghost in release order
   has its counter incremented.
2. Global dot counter (after life loss): a single counter shared by all
   ghosts with fixed thresholds (Pinky=7, Inky=17, Clyde=32).  Reverts to
   personal counters when Clyde exits at 32.
3. Backup timer: force-releases the next ghost if Pac-Man hasn't eaten a
   dot within 4s (levels 1-4) or 3s (levels 5+).

Blinky is never in the house -- only Pinky, Inky, and Clyde are managed.
Release order is always Pinky -> Inky -> Clyde.
"""

from __future__ import annotations

from entities.ghost import GhostMode
from settings import (
    TILE_SIZE,
    Direction,
    GHOST_HOUSE_DOOR_TILE,
    GLOBAL_DOT_COUNTER_PINKY,
    GLOBAL_DOT_COUNTER_INKY,
    GLOBAL_DOT_COUNTER_CLYDE,
    get_ghost_house_dot_counters,
    get_ghost_house_backup_timer,
)

# Bounce animation parameters
_BOUNCE_SPEED = 30.0    # pixels per second for up/down oscillation
_BOUNCE_RANGE = 3.0     # max pixel offset from home position


class GhostHouse:
    """Manages ghost house release logic and in-house bouncing animation."""

    def __init__(self, pinky, inky, clyde, level: int = 1) -> None:
        self.pinky = pinky
        self.inky = inky
        self.clyde = clyde
        self.level: int = level

        # Release order (Blinky is never in the house)
        self.release_order = [pinky, inky, clyde]

        # Personal dot counters
        self._personal_limits: dict = {}
        self._personal_counters: dict = {}

        # Global counter mode (activated on life loss)
        self._use_global: bool = False
        self._global_counter: int = 0
        self._global_limits: dict = {}

        # Backup timer (force-release if no dots eaten for a while)
        self._backup_timer: float = 0.0
        self._backup_limit: float = 4.0

        # Bounce animation state: home Y position and current offset
        self._home_py: dict = {}
        self._bounce_offset: dict = {}
        self._bounce_dir: dict = {}      # 1 = moving down, -1 = moving up

        self.set_level(level)

    def set_level(self, level: int) -> None:
        """Configure counters and limits for the given level."""
        self.level = level
        limits = get_ghost_house_dot_counters(level)
        # limits is (pinky_dots, inky_dots, clyde_dots)
        self._personal_limits = {
            self.pinky: limits[0],
            self.inky: limits[1],
            self.clyde: limits[2],
        }
        self._personal_counters = {
            self.pinky: 0,
            self.inky: 0,
            self.clyde: 0,
        }

        self._global_limits = {
            self.pinky: GLOBAL_DOT_COUNTER_PINKY,
            self.inky: GLOBAL_DOT_COUNTER_INKY,
            self.clyde: GLOBAL_DOT_COUNTER_CLYDE,
        }

        self._use_global = False
        self._global_counter = 0

        self._backup_limit = get_ghost_house_backup_timer(level)
        self._backup_timer = 0.0

        # Store each ghost's home Y position (for bouncing) and reset offsets
        for ghost in self.release_order:
            self._home_py[ghost] = ghost.py
            self._bounce_offset[ghost] = 0.0
            self._bounce_dir[ghost] = 1

    # ------------------------------------------------------------------
    # Pellet / life-loss callbacks
    # ------------------------------------------------------------------

    def on_pellet_eaten(self) -> list:
        """Called when Pac-Man eats a pellet.

        Increments the appropriate counter and returns a list of ghosts
        that should be released (may be empty).
        """
        self._backup_timer = 0.0  # Reset backup timer on any pellet eaten
        releases: list = []

        if self._use_global:
            self._global_counter += 1
            # Check each ghost still in house against global thresholds
            for ghost in self.release_order:
                if ghost.mode == GhostMode.HOUSE and self._global_counter >= self._global_limits[ghost]:
                    releases.append(ghost)

            # When Clyde is released via global counter at 32, revert to personal
            if self.clyde in releases:
                self._use_global = False
        else:
            # Personal counters: only the first ghost still in house gets counted
            for ghost in self.release_order:
                if ghost.mode == GhostMode.HOUSE:
                    self._personal_counters[ghost] += 1
                    if self._personal_counters[ghost] >= self._personal_limits[ghost]:
                        releases.append(ghost)
                    break  # Only the "preferred" ghost's counter increments

        return releases

    def on_life_lost(self) -> None:
        """Switch to global counter mode after a life is lost.

        If already in global counter mode, resets the counter to 0.
        Personal dot counters are NOT reset (they persist across lives).
        """
        self._use_global = True
        self._global_counter = 0
        self._backup_timer = 0.0

    # ------------------------------------------------------------------
    # Update (backup timer + bouncing animation)
    # ------------------------------------------------------------------

    def update(self, dt: float) -> list:
        """Advance backup timer and bounce animation.

        Args:
            dt: Fixed timestep delta (FIXED_DT from settings).

        Returns:
            List of ghosts to force-release via the backup timer (usually
            0 or 1 ghost).
        """
        releases: list = []

        # Backup timer -- only counts when there are ghosts in the house
        has_ghost_in_house = any(g.mode == GhostMode.HOUSE for g in self.release_order)
        if has_ghost_in_house:
            self._backup_timer += dt
            if self._backup_timer >= self._backup_limit:
                self._backup_timer = 0.0
                # Force-release the next ghost in line
                for ghost in self.release_order:
                    if ghost.mode == GhostMode.HOUSE:
                        releases.append(ghost)
                        break

        # Bounce animation for ghosts currently in the house
        for ghost in self.release_order:
            if ghost.mode == GhostMode.HOUSE:
                self._bounce_offset[ghost] += self._bounce_dir[ghost] * _BOUNCE_SPEED * dt
                if self._bounce_offset[ghost] > _BOUNCE_RANGE:
                    self._bounce_offset[ghost] = _BOUNCE_RANGE
                    self._bounce_dir[ghost] = -1
                elif self._bounce_offset[ghost] < -_BOUNCE_RANGE:
                    self._bounce_offset[ghost] = -_BOUNCE_RANGE
                    self._bounce_dir[ghost] = 1
                # Apply offset to ghost's pixel Y position
                ghost.py = self._home_py[ghost] + self._bounce_offset[ghost]

        return releases

    # ------------------------------------------------------------------
    # Release
    # ------------------------------------------------------------------

    def release_ghost(self, ghost, current_mode: GhostMode = GhostMode.SCATTER) -> None:
        """Move a ghost from inside the house to just outside the door.

        The ghost is placed at the center of the tile above the ghost house
        door (same row as Blinky's start), facing LEFT, in the given mode.

        Args:
            ghost: Ghost instance to release.
            current_mode: The scatter/chase mode the ghost should adopt
                          (determined by the ModeTimer in PlayingState).
        """
        door_col, door_row = GHOST_HOUSE_DOOR_TILE
        # Position one tile above the door -- the exit row
        exit_row = door_row - 1
        ghost.px = float(door_col * TILE_SIZE + TILE_SIZE // 2)
        ghost.py = float(exit_row * TILE_SIZE + TILE_SIZE // 2)
        ghost.direction = Direction.LEFT
        ghost.mode = current_mode
        ghost.previous_mode = current_mode
        ghost._move_accumulator = 0.0

        # Reset bounce state
        self._bounce_offset[ghost] = 0.0
        self._bounce_dir[ghost] = 1

    def accept_returning_ghost(self, ghost) -> None:
        """Register a ghost that has re-entered the house after being eaten.

        Sets up the bounce animation state for the ghost so it can be
        managed normally until released again.  The ghost should already
        be in HOUSE mode and positioned inside the house when this is called.

        Args:
            ghost: Ghost instance that just re-entered the house.
        """
        if ghost in self.release_order:
            self._home_py[ghost] = ghost.py
            self._bounce_offset[ghost] = 0.0
            self._bounce_dir[ghost] = 1

    # ------------------------------------------------------------------
    # Reset
    # ------------------------------------------------------------------

    def reset(self) -> None:
        """Reset for a new round (new level or restart).

        Re-reads the ghosts' current positions as home positions and
        resets all counters.
        """
        self.set_level(self.level)

    def reset_for_life(self) -> None:
        """Reset after a life loss.

        Re-reads ghost home positions (they should have been reset by
        their own reset() methods first), resets the backup timer, and
        switches to global counter mode.
        """
        for ghost in self.release_order:
            self._home_py[ghost] = ghost.py
            self._bounce_offset[ghost] = 0.0
            self._bounce_dir[ghost] = 1
        self._backup_timer = 0.0
        self.on_life_lost()
