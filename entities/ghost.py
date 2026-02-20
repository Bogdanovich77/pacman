"""
ghost.py -- Ghost base class and GhostMode enum.

Provides the shared movement system, mode management, and programmatic
rendering for all four ghosts.  Subclasses override chase_target() and
set their scatter corner tile.
"""

from __future__ import annotations

from enum import IntEnum

import pygame

from settings import (
    TILE_SIZE,
    COLS,
    TUNNEL_ROW,
    FIXED_DT,
    BASE_SPEED,
    Direction,
    DIRECTION_VECTORS,
    OPPOSITE_DIRECTION,
    GHOST_SPEED_TABLE,
    GHOST_HOUSE_DOOR_TILE,
    GHOST_SCARED,
    GHOST_WHITE,
    WHITE,
    BLACK,
    PINKY_START_TILE,
    get_level_bracket,
)
from world.pathfinding import choose_direction


class GhostMode(IntEnum):
    """Ghost behavioral modes."""
    SCATTER    = 0
    CHASE      = 1
    FRIGHTENED = 2
    EATEN      = 3
    HOUSE      = 4


class Ghost:
    """Base class for Pac-Man ghosts.

    Handles movement (sub-pixel accumulation, tile-center direction changes),
    mode transitions, and programmatic rendering.  Subclasses must override
    :meth:`chase_target` and set ``scatter_corner`` in their constructor.
    """

    def __init__(
        self,
        name: str,
        color: tuple[int, int, int],
        start_col: int,
        start_row: int,
        scatter_corner: tuple[int, int],
        start_mode: GhostMode = GhostMode.SCATTER,
        start_dir: Direction = Direction.LEFT,
    ) -> None:
        self.name: str = name
        self.color: tuple[int, int, int] = color
        self.scatter_corner: tuple[int, int] = scatter_corner

        # Start tile and direction
        self.start_col: int = start_col
        self.start_row: int = start_row
        self.start_dir: Direction = start_dir
        self.start_mode: GhostMode = start_mode

        # Float position (center of sprite in pixels)
        self.px: float = float(start_col * TILE_SIZE + TILE_SIZE // 2)
        self.py: float = float(start_row * TILE_SIZE + TILE_SIZE // 2)

        # Current direction
        self.direction: Direction = start_dir

        # Mode management
        self.mode: GhostMode = start_mode
        self.previous_mode: GhostMode = GhostMode.SCATTER

        # Frightened timer (managed externally, but tracked here)
        self.frightened_timer: float = 0.0
        self.frightened_flashing: bool = False

        # Sub-pixel movement accumulator
        self._move_accumulator: float = 0.0

        # Eaten-mode re-entry: True when the ghost has reached the house door
        # and is descending into the house interior.
        self._entering_house: bool = False

        # Level (set externally for speed lookups)
        self.level: int = 1

        # Pre-render ghost surfaces for each state
        self._surfaces: dict[str, pygame.Surface] | None = None

    # ------------------------------------------------------------------
    # Abstract methods -- subclasses MUST override
    # ------------------------------------------------------------------

    def chase_target(self, pacman, blinky=None) -> tuple[int, int]:
        """Return the chase-mode target tile (col, row).

        Must be implemented by each ghost subclass.

        Args:
            pacman: PacMan entity for position/direction.
            blinky: Blinky ghost instance (needed by Inky).

        Returns:
            Target tile as (col, row).
        """
        raise NotImplementedError(
            f"{self.__class__.__name__} must implement chase_target()"
        )

    # ------------------------------------------------------------------
    # Target selection
    # ------------------------------------------------------------------

    def get_target(self, pacman, blinky=None) -> tuple[int, int] | None:
        """Return the current target tile based on mode.

        Args:
            pacman: PacMan entity.
            blinky: Blinky ghost instance (needed by Inky).

        Returns:
            Target tile (col, row), or None for HOUSE mode.
        """
        if self.mode == GhostMode.SCATTER:
            return self.scatter_corner
        if self.mode == GhostMode.CHASE:
            return self.chase_target(pacman, blinky)
        if self.mode == GhostMode.EATEN:
            return GHOST_HOUSE_DOOR_TILE
        # FRIGHTENED and HOUSE return None -- handled separately
        return None

    # ------------------------------------------------------------------
    # Position helpers
    # ------------------------------------------------------------------

    @property
    def tile(self) -> tuple[int, int]:
        """Current tile position as (col, row)."""
        return int(self.px) // TILE_SIZE, int(self.py) // TILE_SIZE

    @property
    def at_tile_center(self) -> bool:
        """True if the ghost is at the center of its current tile."""
        cx = (self.tile[0] * TILE_SIZE) + TILE_SIZE // 2
        cy = (self.tile[1] * TILE_SIZE) + TILE_SIZE // 2
        return abs(self.px - cx) < 0.5 and abs(self.py - cy) < 0.5

    def _snap_to_tile_center(self) -> None:
        """Snap position to exact tile center."""
        col, row = self.tile
        self.px = float(col * TILE_SIZE + TILE_SIZE // 2)
        self.py = float(row * TILE_SIZE + TILE_SIZE // 2)

    # ------------------------------------------------------------------
    # Speed
    # ------------------------------------------------------------------

    def _get_speed(self, maze) -> float:
        """Return current speed in pixels per second.

        Uses the ghost speed table from settings, adjusted for tunnel tiles.
        """
        bracket = get_level_bracket(self.level)
        normal_pct, tunnel_pct, fright_pct, eaten_pct = GHOST_SPEED_TABLE[bracket]

        if self.mode == GhostMode.EATEN:
            return eaten_pct * BASE_SPEED
        if self.mode == GhostMode.FRIGHTENED:
            # Check tunnel first -- tunnel speed is slower than frightened
            col, row = self.tile
            if maze.is_tunnel(col, row):
                return tunnel_pct * BASE_SPEED
            return fright_pct * BASE_SPEED

        # Normal (SCATTER / CHASE) -- check tunnel
        col, row = self.tile
        if maze.is_tunnel(col, row):
            return tunnel_pct * BASE_SPEED
        return normal_pct * BASE_SPEED

    # ------------------------------------------------------------------
    # Update
    # ------------------------------------------------------------------

    def update(self, maze, pacman, blinky=None) -> None:
        """Advance the ghost by one fixed-timestep tick.

        Handles speed calculation, sub-pixel accumulation, direction
        selection at tile centers, and tunnel wrap-around.

        Args:
            maze: Maze instance for tile queries.
            pacman: PacMan entity for targeting.
            blinky: Blinky ghost instance (needed by Inky).
        """
        if self.mode == GhostMode.HOUSE:
            # House mode movement is handled separately by PlayingState
            return

        # Handle entering-house descent (eaten ghost moving into house)
        if self._entering_house:
            self._update_entering_house()
            return

        # Calculate speed and distance to move this tick
        speed = self._get_speed(maze)
        self._move_accumulator += speed * FIXED_DT

        # Move in integer pixel increments
        while self._move_accumulator >= 1.0:
            self._move_accumulator -= 1.0

            # At tile center: choose direction toward target
            if self.at_tile_center:
                self._snap_to_tile_center()

                # Check if eaten ghost has reached the house door tile
                if self.mode == GhostMode.EATEN and self.tile == GHOST_HOUSE_DOOR_TILE:
                    self._begin_entering_house()
                    return

                self._choose_next_direction(maze, pacman, blinky)

            # Move one pixel in the current direction
            dx, dy = DIRECTION_VECTORS[self.direction]
            self.px += dx
            self.py += dy

            # Tunnel wrap-around
            col, row = self.tile
            if row == TUNNEL_ROW:
                if self.px < -TILE_SIZE // 2:
                    self.px += COLS * TILE_SIZE
                elif self.px >= COLS * TILE_SIZE + TILE_SIZE // 2:
                    self.px -= COLS * TILE_SIZE

    def _choose_next_direction(self, maze, pacman, blinky=None) -> None:
        """Select the next direction at a tile center.

        For FRIGHTENED mode, a random valid direction is chosen (excluding
        reverse) using the seeded RNG stored by :meth:`enter_frightened`.
        For all other modes, the pathfinding system selects the direction
        minimizing Euclidean distance to the target tile.
        """
        col, row = self.tile

        if self.mode == GhostMode.FRIGHTENED:
            self._choose_frightened_direction(col, row, maze)
            return

        target = self.get_target(pacman, blinky)
        if target is None:
            return

        can_use_door = self.mode == GhostMode.EATEN
        new_dir = choose_direction(
            col, row, self.direction, target[0], target[1], maze, can_use_door
        )
        self.direction = new_dir

    def _choose_frightened_direction(self, col: int, row: int, maze) -> None:
        """Pick a random valid direction for frightened mode.

        Collects all passable directions (excluding reverse), then selects
        one at random using the seeded RNG.  Falls back to normal
        pathfinding toward the scatter corner if no RNG is available.
        """
        reverse = OPPOSITE_DIRECTION[self.direction]
        valid: list[Direction] = []

        for direction in Direction:
            if direction == reverse:
                continue
            dx, dy = DIRECTION_VECTORS[direction]
            if maze.can_move(col + dx, row + dy):
                valid.append(direction)

        if not valid:
            # Dead end -- only option is to reverse
            self.direction = reverse
            return

        rng = getattr(self, "_rng", None)
        if rng is not None:
            self.direction = rng.choice(valid)
        else:
            # No RNG available -- fall back to first valid direction
            self.direction = valid[0]

    # ------------------------------------------------------------------
    # Eaten-mode house re-entry
    # ------------------------------------------------------------------

    # Target Y position for house re-entry: center of ghost house interior
    # (Pinky's start row, which is the center of the house).
    _HOUSE_CENTER_ROW: int = PINKY_START_TILE[1]

    def _begin_entering_house(self) -> None:
        """Start the house re-entry sequence.

        Called when an eaten ghost reaches the ghost house door tile.
        The ghost faces downward and begins descending into the house.
        """
        self._entering_house = True
        self.direction = Direction.DOWN
        self._move_accumulator = 0.0

    def _update_entering_house(self) -> None:
        """Move the ghost downward into the house interior at eaten speed.

        Once the ghost reaches the house center row, it switches to HOUSE
        mode so the GhostHouse manager can handle bounce and release.
        """
        # Target pixel Y: center of the house center row
        target_py = float(self._HOUSE_CENTER_ROW * TILE_SIZE + TILE_SIZE // 2)

        # Use eaten speed for the descent
        bracket = get_level_bracket(self.level)
        _, _, _, eaten_pct = GHOST_SPEED_TABLE[bracket]
        speed = eaten_pct * BASE_SPEED

        self._move_accumulator += speed * FIXED_DT

        while self._move_accumulator >= 1.0:
            self._move_accumulator -= 1.0
            self.py += 1  # Always moving down

            if self.py >= target_py:
                # Arrived at house center -- complete re-entry
                self.py = target_py
                # Center horizontally on the house center column
                door_col = GHOST_HOUSE_DOOR_TILE[0]
                self.px = float(door_col * TILE_SIZE + TILE_SIZE // 2)
                self._entering_house = False
                self._move_accumulator = 0.0
                self.mode = GhostMode.HOUSE
                self.direction = Direction.DOWN
                return

    # ------------------------------------------------------------------
    # Mode transitions
    # ------------------------------------------------------------------

    def enter_frightened(self, rng=None) -> None:
        """Switch to FRIGHTENED mode and reverse direction.

        Args:
            rng: Seeded random.Random instance (used for random wandering).
                 Stored for frightened direction choices.
        """
        if self.mode in (GhostMode.EATEN, GhostMode.HOUSE):
            return
        self.previous_mode = self.mode
        self.mode = GhostMode.FRIGHTENED
        self.frightened_flashing = False
        self._rng = rng
        self.reverse_direction()

    def exit_frightened(self) -> None:
        """Return to the mode that was active before frightened."""
        if self.mode != GhostMode.FRIGHTENED:
            return
        self.mode = self.previous_mode

    def enter_eaten(self) -> None:
        """Switch to EATEN mode (eyes only, heading to ghost house)."""
        self.mode = GhostMode.EATEN
        self.frightened_timer = 0.0
        self.frightened_flashing = False
        self._entering_house = False

    def set_mode(self, mode: GhostMode) -> None:
        """Set mode directly (used for scatter/chase transitions).

        Triggers a direction reversal on scatter<->chase transitions.
        """
        if self.mode in (GhostMode.FRIGHTENED, GhostMode.EATEN, GhostMode.HOUSE):
            # Don't change mode during these states; store for later
            self.previous_mode = mode
            return
        old_mode = self.mode
        self.mode = mode
        # Reverse direction on scatter<->chase transition
        if (old_mode == GhostMode.SCATTER and mode == GhostMode.CHASE) or \
           (old_mode == GhostMode.CHASE and mode == GhostMode.SCATTER):
            self.reverse_direction()

    def reverse_direction(self) -> None:
        """Reverse to the opposite direction."""
        self.direction = OPPOSITE_DIRECTION[self.direction]

    # ------------------------------------------------------------------
    # Reset
    # ------------------------------------------------------------------

    def reset(self) -> None:
        """Reset ghost to starting position and state."""
        self.px = float(self.start_col * TILE_SIZE + TILE_SIZE // 2)
        self.py = float(self.start_row * TILE_SIZE + TILE_SIZE // 2)
        self.direction = self.start_dir
        self.mode = self.start_mode
        self.previous_mode = GhostMode.SCATTER
        self.frightened_timer = 0.0
        self.frightened_flashing = False
        self._move_accumulator = 0.0
        self._entering_house = False

    # ------------------------------------------------------------------
    # Rendering
    # ------------------------------------------------------------------

    def draw(self, surface: pygame.Surface) -> None:
        """Draw the ghost programmatically using pygame.draw.

        Normal: colored body with white eyes and directional pupils.
        Frightened: blue body with scared face.
        Frightened (flashing): alternates blue and white.
        Eaten: eyes only.
        """
        # Top-left corner of the ghost bounding box (TILE_SIZE x TILE_SIZE)
        x = int(self.px) - TILE_SIZE // 2
        y = int(self.py) - TILE_SIZE // 2

        if self.mode == GhostMode.EATEN:
            self._draw_eyes(surface, x, y, WHITE)
            return

        if self.mode == GhostMode.FRIGHTENED:
            body_color = GHOST_WHITE if self.frightened_flashing else GHOST_SCARED
            self._draw_body(surface, x, y, body_color)
            self._draw_scared_face(surface, x, y, body_color)
            return

        # Normal: SCATTER, CHASE, HOUSE
        self._draw_body(surface, x, y, self.color)
        self._draw_eyes(surface, x, y, self.color)

    def _draw_body(
        self, surface: pygame.Surface, x: int, y: int, color: tuple[int, int, int]
    ) -> None:
        """Draw the ghost body: rounded top half + wavy bottom."""
        size = TILE_SIZE
        half = size // 2
        cx = x + half
        cy = y + half

        # Upper body: semicircle (top half)
        pygame.draw.circle(surface, color, (cx, cy - 1), half)

        # Lower body: rectangle filling the bottom half
        pygame.draw.rect(surface, color, (x, cy - 1, size, half + 1))

        # Wavy bottom: three bumps using small triangles cut out
        wave_h = 3
        wave_w = size // 3
        for i in range(3):
            bx = x + i * wave_w + wave_w // 2
            by = y + size
            points = [
                (bx - wave_w // 2, by),
                (bx, by - wave_h),
                (bx + wave_w // 2, by),
            ]
            pygame.draw.polygon(surface, BLACK, points)

    def _draw_eyes(
        self, surface: pygame.Surface, x: int, y: int, body_color: tuple[int, int, int]
    ) -> None:
        """Draw two white eyes with colored pupils pointing in the movement direction."""
        size = TILE_SIZE
        half = size // 2

        # Eye positions (relative to bounding box)
        left_eye_cx = x + half - 3
        right_eye_cx = x + half + 3
        eye_cy = y + half - 2

        eye_w = 3
        eye_h = 4

        # White sclera
        pygame.draw.ellipse(
            surface, WHITE,
            (left_eye_cx - eye_w, eye_cy - eye_h, eye_w * 2, eye_h * 2),
        )
        pygame.draw.ellipse(
            surface, WHITE,
            (right_eye_cx - eye_w, eye_cy - eye_h, eye_w * 2, eye_h * 2),
        )

        # Pupil offset based on direction
        pupil_offsets = {
            Direction.UP:    (0, -2),
            Direction.DOWN:  (0, 2),
            Direction.LEFT:  (-2, 0),
            Direction.RIGHT: (2, 0),
        }
        px_off, py_off = pupil_offsets.get(self.direction, (0, 0))

        # Blue/dark pupils
        pupil_r = 2
        pygame.draw.circle(
            surface, (33, 33, 222),
            (left_eye_cx + px_off, eye_cy + py_off), pupil_r,
        )
        pygame.draw.circle(
            surface, (33, 33, 222),
            (right_eye_cx + px_off, eye_cy + py_off), pupil_r,
        )

    def _draw_scared_face(
        self, surface: pygame.Surface, x: int, y: int, body_color: tuple[int, int, int]
    ) -> None:
        """Draw the frightened face: small eyes and wavy mouth."""
        size = TILE_SIZE
        half = size // 2

        # Determine face color: opposite of body for contrast
        face_color = GHOST_SCARED if body_color == GHOST_WHITE else GHOST_WHITE

        # Small dot eyes
        left_eye_x = x + half - 3
        right_eye_x = x + half + 3
        eye_y = y + half - 2
        pygame.draw.circle(surface, face_color, (left_eye_x, eye_y), 1)
        pygame.draw.circle(surface, face_color, (right_eye_x, eye_y), 1)

        # Wavy mouth (zigzag line)
        mouth_y = y + half + 2
        mouth_points = []
        for i in range(5):
            mx = x + 3 + i * 2
            my = mouth_y + (1 if i % 2 == 0 else -1)
            mouth_points.append((mx, my))
        if len(mouth_points) >= 2:
            pygame.draw.lines(surface, face_color, False, mouth_points, 1)
