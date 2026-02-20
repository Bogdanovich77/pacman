"""Tests for ghost chase-mode targeting logic.

Each ghost has a distinct chase_target() implementation.  These tests
verify the targeting math without needing a running game -- we construct
minimal PacMan/Ghost instances, set their tile positions, and call
chase_target() directly.
"""

import math

from entities.blinky import Blinky
from entities.clyde import Clyde
from entities.inky import Inky
from entities.pacman import PacMan
from entities.pinky import Pinky
from settings import (
    BLINKY_SCATTER_TARGET,
    CLYDE_SCATTER_TARGET,
    Direction,
    TILE_SIZE,
)


# -----------------------------------------------------------------------
# Helpers
# -----------------------------------------------------------------------

def _place_at_tile(entity, col: int, row: int) -> None:
    """Move an entity's pixel position to the center of the given tile."""
    entity.px = float(col * TILE_SIZE + TILE_SIZE // 2)
    entity.py = float(row * TILE_SIZE + TILE_SIZE // 2)


# -----------------------------------------------------------------------
# Blinky -- direct chase (targets Pac-Man's current tile)
# -----------------------------------------------------------------------

class TestBlinkyTargeting:
    """Blinky always targets Pac-Man's exact tile."""

    def test_blinky_targets_pacman_tile(self):
        blinky = Blinky()
        pacman = PacMan()
        _place_at_tile(pacman, 10, 15)

        target = blinky.chase_target(pacman)
        assert target == (10, 15)

    def test_blinky_targets_pacman_different_position(self):
        blinky = Blinky()
        pacman = PacMan()
        _place_at_tile(pacman, 3, 27)

        target = blinky.chase_target(pacman)
        assert target == (3, 27)

    def test_blinky_get_target_in_chase_mode(self):
        """get_target() delegates to chase_target() when in CHASE mode."""
        from entities.ghost import GhostMode

        blinky = Blinky()
        blinky.mode = GhostMode.CHASE
        pacman = PacMan()
        _place_at_tile(pacman, 20, 5)

        target = blinky.get_target(pacman)
        assert target == (20, 5)

    def test_blinky_scatter_target(self):
        """In SCATTER mode (no Elroy), Blinky targets his scatter corner."""
        from entities.ghost import GhostMode

        blinky = Blinky()
        blinky.mode = GhostMode.SCATTER
        blinky.elroy_level = 0
        pacman = PacMan()

        target = blinky.get_target(pacman)
        assert target == BLINKY_SCATTER_TARGET

    def test_blinky_elroy_overrides_scatter(self):
        """When Cruise Elroy is active, Blinky uses chase target even in SCATTER."""
        from entities.ghost import GhostMode

        blinky = Blinky()
        blinky.mode = GhostMode.SCATTER
        blinky.elroy_level = 1
        pacman = PacMan()
        _place_at_tile(pacman, 15, 20)

        target = blinky.get_target(pacman)
        assert target == (15, 20), "Elroy Blinky should chase Pac-Man even in scatter"


# -----------------------------------------------------------------------
# Pinky -- 4 tiles ahead of Pac-Man (with UP overflow bug)
# -----------------------------------------------------------------------

class TestPinkyTargeting:
    """Pinky targets 4 tiles ahead of Pac-Man's direction."""

    def test_pinky_right(self):
        """Pac-Man facing RIGHT at (10, 15) -> target is (14, 15)."""
        pinky = Pinky()
        pacman = PacMan()
        _place_at_tile(pacman, 10, 15)
        pacman.direction = Direction.RIGHT

        target = pinky.chase_target(pacman)
        assert target == (14, 15)

    def test_pinky_left(self):
        """Pac-Man facing LEFT at (10, 15) -> target is (6, 15)."""
        pinky = Pinky()
        pacman = PacMan()
        _place_at_tile(pacman, 10, 15)
        pacman.direction = Direction.LEFT

        target = pinky.chase_target(pacman)
        assert target == (6, 15)

    def test_pinky_down(self):
        """Pac-Man facing DOWN at (10, 15) -> target is (10, 19)."""
        pinky = Pinky()
        pacman = PacMan()
        _place_at_tile(pacman, 10, 15)
        pacman.direction = Direction.DOWN

        target = pinky.chase_target(pacman)
        assert target == (10, 19)

    def test_pinky_up_overflow_bug(self):
        """Pac-Man facing UP at (10, 15) -> target is (6, 11).

        The original arcade had an overflow bug: when facing UP, the target
        shifts 4 tiles up AND 4 tiles to the left.
        """
        pinky = Pinky()
        pacman = PacMan()
        _place_at_tile(pacman, 10, 15)
        pacman.direction = Direction.UP

        target = pinky.chase_target(pacman)
        assert target == (6, 11), (
            "UP overflow bug: target should be 4 up AND 4 left"
        )

    def test_pinky_up_overflow_at_origin(self):
        """UP overflow near the top-left corner produces negative coordinates."""
        pinky = Pinky()
        pacman = PacMan()
        _place_at_tile(pacman, 2, 3)
        pacman.direction = Direction.UP

        target = pinky.chase_target(pacman)
        # 4 up: row 3-4 = -1; 4 left: col 2-4 = -2
        assert target == (-2, -1)


# -----------------------------------------------------------------------
# Inky -- Blinky-relative vector doubled
# -----------------------------------------------------------------------

class TestInkyTargeting:
    """Inky uses the vector from Blinky through 2-ahead-of-Pac-Man, doubled."""

    def test_inky_basic(self):
        """Standard Inky targeting: Pac-Man at (10, 15) facing RIGHT,
        Blinky at (8, 15).

        2 ahead of Pac-Man (RIGHT): (12, 15).
        Vector from Blinky (8, 15) to (12, 15) = (4, 0).
        Doubled: (12 + 4, 15 + 0) = (16, 15).
        """
        inky = Inky()
        blinky = Blinky()
        pacman = PacMan()

        _place_at_tile(pacman, 10, 15)
        pacman.direction = Direction.RIGHT
        _place_at_tile(blinky, 8, 15)

        target = inky.chase_target(pacman, blinky)
        assert target == (16, 15)

    def test_inky_vertical(self):
        """Pac-Man at (14, 20) facing DOWN, Blinky at (14, 16).

        2 ahead (DOWN): (14, 22).
        Vector from Blinky (14, 16) to (14, 22) = (0, 6).
        Doubled: (14, 22 + 6) = (14, 28).
        """
        inky = Inky()
        blinky = Blinky()
        pacman = PacMan()

        _place_at_tile(pacman, 14, 20)
        pacman.direction = Direction.DOWN
        _place_at_tile(blinky, 14, 16)

        target = inky.chase_target(pacman, blinky)
        assert target == (14, 28)

    def test_inky_up_overflow_bug(self):
        """Inky also applies the UP overflow bug on the 2-ahead point.

        Pac-Man at (10, 15) facing UP.
        2 ahead (UP): row 15-2 = 13, but with overflow: col 10-2 = 8.
        So intermediate point is (8, 13).
        Blinky at (6, 13).
        Vector from (6, 13) to (8, 13) = (2, 0).
        Doubled: (8 + 2, 13 + 0) = (10, 13).
        """
        inky = Inky()
        blinky = Blinky()
        pacman = PacMan()

        _place_at_tile(pacman, 10, 15)
        pacman.direction = Direction.UP
        _place_at_tile(blinky, 6, 13)

        target = inky.chase_target(pacman, blinky)
        assert target == (10, 13)

    def test_inky_no_blinky_fallback(self):
        """Without Blinky, Inky returns the 2-ahead intermediate point."""
        inky = Inky()
        pacman = PacMan()
        _place_at_tile(pacman, 10, 15)
        pacman.direction = Direction.RIGHT

        target = inky.chase_target(pacman, blinky=None)
        # 2 ahead of (10, 15) facing RIGHT = (12, 15)
        assert target == (12, 15)


# -----------------------------------------------------------------------
# Clyde -- distance-based switching (chase if >8, scatter if <=8)
# -----------------------------------------------------------------------

class TestClydeTargeting:
    """Clyde chases Pac-Man when far (>8 tiles), scatters when close."""

    def test_clyde_far_targets_pacman(self):
        """Clyde at (1, 1), Pac-Man at (20, 20) -- distance ~26.9 > 8."""
        clyde = Clyde()
        pacman = PacMan()
        _place_at_tile(clyde, 1, 1)
        _place_at_tile(pacman, 20, 20)

        target = clyde.chase_target(pacman)
        assert target == (20, 20)

    def test_clyde_near_targets_scatter_corner(self):
        """Clyde at (10, 15), Pac-Man at (12, 15) -- distance 2 < 8."""
        clyde = Clyde()
        pacman = PacMan()
        _place_at_tile(clyde, 10, 15)
        _place_at_tile(pacman, 12, 15)

        target = clyde.chase_target(pacman)
        assert target == CLYDE_SCATTER_TARGET

    def test_clyde_exactly_8_tiles_scatters(self):
        """At exactly 8 tiles distance, Clyde should scatter (not >8)."""
        clyde = Clyde()
        pacman = PacMan()
        _place_at_tile(clyde, 10, 15)
        _place_at_tile(pacman, 18, 15)  # distance = 8

        target = clyde.chase_target(pacman)
        assert target == CLYDE_SCATTER_TARGET, (
            "At exactly 8 tiles, Clyde scatters (condition is >8, not >=8)"
        )

    def test_clyde_just_over_8_tiles_chases(self):
        """Just over 8 tiles distance -- Clyde should chase."""
        clyde = Clyde()
        pacman = PacMan()
        _place_at_tile(clyde, 10, 15)
        _place_at_tile(pacman, 19, 15)  # distance = 9 > 8

        target = clyde.chase_target(pacman)
        assert target == (19, 15)

    def test_clyde_diagonal_distance(self):
        """Diagonal distance calculation (Euclidean, not Manhattan)."""
        clyde = Clyde()
        pacman = PacMan()
        _place_at_tile(clyde, 10, 10)
        _place_at_tile(pacman, 16, 16)
        # distance = sqrt(6^2 + 6^2) = sqrt(72) ~= 8.485 > 8

        target = clyde.chase_target(pacman)
        assert target == (16, 16), "Diagonal distance ~8.49 > 8, should chase"
