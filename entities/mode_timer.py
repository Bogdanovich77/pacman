"""
mode_timer.py -- Manages the scatter/chase mode schedule for all ghosts.

Handles the 8-phase scatter/chase timing cycle, frightened mode activation
and expiration, ghost-chain scoring, and flashing near the end of
frightened mode.  Timer pauses during frightened mode and resumes when it
ends.
"""

from __future__ import annotations

from settings import (
    SCATTER_CHASE_TIMING,
    GHOST_CHAIN_SCORES,
    get_level_bracket,
    get_frightened_duration,
)
from entities.ghost import GhostMode


class ModeTimer:
    """Manages the scatter/chase mode schedule for all ghosts.

    One instance per game / per level.  PlayingState calls :meth:`update`
    each tick and :meth:`enter_frightened` when a power pellet is eaten.
    """

    def __init__(self, level: int = 1) -> None:
        self.level: int = level

        # Scatter/chase phase tracking
        self.phase_index: int = 0
        self.phase_timer: float = 0.0  # elapsed seconds in current phase

        # Frightened state
        self.frightened: bool = False
        self.frightened_timer: float = 0.0
        self.frightened_duration: float = 0.0
        self.frightened_flashes: int = 0
        self.flash_timer: float = 0.0
        self.is_flashing: bool = False

        # Ghost-chain scoring (200 -> 400 -> 800 -> 1600, resets per pellet)
        self.ghost_chain_index: int = 0

        self._load_schedule()

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------

    def _load_schedule(self) -> None:
        """Load the scatter/chase schedule for the current level bracket."""
        bracket = get_level_bracket(self.level)
        self.schedule: list[tuple[str, float | None]] = SCATTER_CHASE_TIMING[bracket]

    # ------------------------------------------------------------------
    # Level management
    # ------------------------------------------------------------------

    def set_level(self, level: int) -> None:
        """Configure for a new level and reset all timers."""
        self.level = level
        self.phase_index = 0
        self.phase_timer = 0.0
        self.frightened = False
        self.frightened_timer = 0.0
        self.frightened_duration = 0.0
        self.frightened_flashes = 0
        self.flash_timer = 0.0
        self.is_flashing = False
        self.ghost_chain_index = 0
        self._load_schedule()

    # ------------------------------------------------------------------
    # Phase queries
    # ------------------------------------------------------------------

    def get_current_mode(self) -> GhostMode:
        """Return the current scatter/chase mode from the schedule.

        When the schedule is exhausted, defaults to CHASE (permanent).
        """
        if self.phase_index < len(self.schedule):
            mode_name, _ = self.schedule[self.phase_index]
            return GhostMode.SCATTER if mode_name == "scatter" else GhostMode.CHASE
        return GhostMode.CHASE

    # ------------------------------------------------------------------
    # Per-tick update
    # ------------------------------------------------------------------

    def update(self, dt: float, ghosts: list) -> dict[str, bool]:
        """Advance timers by *dt* seconds.  Called once per fixed tick.

        Args:
            dt: Fixed timestep (FIXED_DT).
            ghosts: List of Ghost instances managed by this timer.

        Returns:
            Dict of event flags that occurred this tick:
              - ``mode_changed``      -- a scatter/chase transition happened
              - ``frightened_ended``   -- frightened mode just expired
              - ``flashing``          -- currently in the flashing window
        """
        events: dict[str, bool] = {
            "mode_changed": False,
            "frightened_ended": False,
            "flashing": False,
        }

        # --- Frightened mode active: count down, handle flashing/expiry ---
        if self.frightened:
            self.frightened_timer -= dt

            # Flashing near the end of frightened mode
            if self.frightened_flashes > 0:
                # Flash window starts this many seconds before expiry.
                # Each flash cycle is ~1/3 s (toggle every ~0.167 s).
                flash_start_time = (2.0 * self.frightened_flashes) / 6.0
                if self.frightened_timer <= flash_start_time:
                    self.flash_timer += dt
                    # Toggle every ~9 frames at 60fps (~0.15 s)
                    if self.flash_timer >= 0.15:
                        self.flash_timer -= 0.15
                        self.is_flashing = not self.is_flashing
                    events["flashing"] = True

                    # Propagate flashing state to individual ghosts
                    for ghost in ghosts:
                        if ghost.mode == GhostMode.FRIGHTENED:
                            ghost.frightened_flashing = self.is_flashing

            # Frightened timer expired
            if self.frightened_timer <= 0:
                self.frightened = False
                self.is_flashing = False
                self.flash_timer = 0.0
                events["frightened_ended"] = True

                for ghost in ghosts:
                    if ghost.mode == GhostMode.FRIGHTENED:
                        ghost.exit_frightened()
                        ghost.frightened_flashing = False

            # Scatter/chase timer is PAUSED during frightened -- return early
            return events

        # --- Normal scatter/chase timing ---
        if self.phase_index >= len(self.schedule):
            return events  # Schedule exhausted; permanent chase

        _, duration = self.schedule[self.phase_index]
        if duration is None:
            return events  # Current phase is permanent

        self.phase_timer += dt
        if self.phase_timer >= duration:
            # Advance to the next phase
            self.phase_timer = 0.0
            self.phase_index += 1
            events["mode_changed"] = True

            new_mode = self.get_current_mode()
            for ghost in ghosts:
                ghost.set_mode(new_mode)

        return events

    # ------------------------------------------------------------------
    # Frightened mode
    # ------------------------------------------------------------------

    def enter_frightened(self, ghosts: list, rng) -> None:
        """Activate frightened mode for all eligible ghosts.

        Called when Pac-Man eats a power pellet.  If frightened is already
        active (re-activation), the timer is reset, still-frightened ghosts
        reverse again, and the ghost-chain score resets.

        Args:
            ghosts: List of Ghost instances.
            rng: ``random.Random`` instance for seeded random direction
                 choices during frightened movement.
        """
        duration, flashes = get_frightened_duration(self.level)

        if duration <= 0:
            # No frightened mode at this level -- still reverse eligible
            # ghosts and reset the chain counter.
            for ghost in ghosts:
                if ghost.mode not in (GhostMode.EATEN, GhostMode.HOUSE):
                    ghost.reverse_direction()
            self.ghost_chain_index = 0
            return

        self.frightened = True
        self.frightened_timer = float(duration)
        self.frightened_duration = float(duration)
        self.frightened_flashes = flashes
        self.flash_timer = 0.0
        self.is_flashing = False
        self.ghost_chain_index = 0

        for ghost in ghosts:
            ghost.enter_frightened(rng)

    # ------------------------------------------------------------------
    # Scoring
    # ------------------------------------------------------------------

    def get_ghost_eat_score(self) -> int:
        """Return the score for eating the next ghost in the chain.

        The chain doubles each time: 200, 400, 800, 1600.
        Caps at the maximum value after 4 ghosts.
        """
        if self.ghost_chain_index < len(GHOST_CHAIN_SCORES):
            score = GHOST_CHAIN_SCORES[self.ghost_chain_index]
            self.ghost_chain_index += 1
            return score
        return GHOST_CHAIN_SCORES[-1]

    # ------------------------------------------------------------------
    # Reset
    # ------------------------------------------------------------------

    def reset(self) -> None:
        """Full reset for a new level or game restart."""
        self.phase_index = 0
        self.phase_timer = 0.0
        self.frightened = False
        self.frightened_timer = 0.0
        self.frightened_duration = 0.0
        self.frightened_flashes = 0
        self.flash_timer = 0.0
        self.is_flashing = False
        self.ghost_chain_index = 0
        self._load_schedule()
