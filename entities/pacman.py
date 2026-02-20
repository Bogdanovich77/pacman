"""
pacman.py -- Pac-Man entity: movement with sub-pixel accumulation,
input buffering (8-frame expiry), tile-center direction changes,
and programmatic rendering.
"""

from __future__ import annotations

import math

import pygame

from settings import (
    TILE_SIZE,
    COLS,
    LOGICAL_WIDTH,
    FIXED_DT,
    BASE_SPEED,
    INPUT_BUFFER_FRAMES,
    PAC_YELLOW,
    BLACK,
    Direction,
    DIRECTION_VECTORS,
    OPPOSITE_DIRECTION,
    PACMAN_START_TILE,
    PACMAN_START_DIR,
    PACMAN_SPEED_TABLE,
    PACMAN_FRIGHT_SPEED_TABLE,
    get_level_bracket,
)


# Half-tile offset: position at tile center = col*TILE + HALF
_HALF = TILE_SIZE // 2


class PacMan:
    """Pac-Man player entity with authentic arcade movement."""

    def __init__(self) -> None:
        # Pixel position (float) -- represents Pac-Man's center
        start_px, start_py = _tile_to_center(*PACMAN_START_TILE)
        self.px: float = float(start_px)
        self.py: float = float(start_py)

        # Direction state
        self.direction: Direction = PACMAN_START_DIR
        self.queued_dir: Direction | None = None
        self.queue_timer: int = 0

        # Movement state
        self.moving: bool = True
        self.eating_pause: int = 0  # frames to freeze after eating

        # Speed
        self.level: int = 1
        self._speed_pct: float = PACMAN_SPEED_TABLE["1"][0]  # normal
        self._eating: bool = False  # True when using eating speed
        self._frightened: bool = False  # True when ghosts are frightened

        # Sub-pixel accumulators
        self._accum_x: float = 0.0
        self._accum_y: float = 0.0

        # Animation
        self._anim_frame: int = 0
        self._anim_timer: int = 0

    # ------------------------------------------------------------------
    # Properties
    # ------------------------------------------------------------------

    @property
    def tile(self) -> tuple[int, int]:
        """Current tile (col, row) based on pixel center position."""
        return int(self.px) // TILE_SIZE, int(self.py) // TILE_SIZE

    @property
    def at_tile_center(self) -> bool:
        """True if Pac-Man's center aligns with a tile center."""
        return (
            int(self.px) % TILE_SIZE == _HALF
            and int(self.py) % TILE_SIZE == _HALF
        )

    # ------------------------------------------------------------------
    # Input
    # ------------------------------------------------------------------

    def handle_input(self, direction: Direction) -> None:
        """Buffer a direction input.  180-degree reversals apply immediately."""
        self.queued_dir = direction
        self.queue_timer = INPUT_BUFFER_FRAMES

        # Instant 180-degree reversal (allowed mid-tile)
        if direction == OPPOSITE_DIRECTION.get(self.direction):
            self.direction = direction
            self.queued_dir = None
            self.queue_timer = 0

    # ------------------------------------------------------------------
    # Speed control
    # ------------------------------------------------------------------

    def set_level(self, level: int) -> None:
        """Update level for speed lookup."""
        self.level = level
        self._update_speed()

    def set_speed_mode(self, eating: bool = False, frightened: bool = False) -> None:
        """Switch between normal / eating / frightened speed modes."""
        self._eating = eating
        self._frightened = frightened
        self._update_speed()

    def _update_speed(self) -> None:
        """Recalculate speed percentage from settings tables."""
        bracket = get_level_bracket(self.level)
        if self._frightened:
            table = PACMAN_FRIGHT_SPEED_TABLE[bracket]
        else:
            table = PACMAN_SPEED_TABLE[bracket]
        # table = (normal_pct, eating_pct)
        self._speed_pct = table[1] if self._eating else table[0]

    # ------------------------------------------------------------------
    # Eating pause
    # ------------------------------------------------------------------

    def eat_pellet(self, frames: int) -> None:
        """Freeze Pac-Man for *frames* ticks after eating a pellet."""
        self.eating_pause = frames

    # ------------------------------------------------------------------
    # Movement update (called once per fixed tick)
    # ------------------------------------------------------------------

    def update(self, maze) -> None:
        """Advance Pac-Man by one fixed-timestep tick."""
        # Eating pause: skip movement this tick
        if self.eating_pause > 0:
            self.eating_pause -= 1
            return

        # If already at tile center, handle direction changes / wall check
        # BEFORE accumulating any movement this tick.
        if self.at_tile_center:
            self._handle_tile_center(maze)
            if not self.moving:
                # Blocked -- still advance animation but don't move
                self._advance_animation()
                return

        # Speed in pixels for this tick
        speed = BASE_SPEED * self._speed_pct * FIXED_DT

        dx, dy = DIRECTION_VECTORS[self.direction]

        # Accumulate sub-pixel motion
        self._accum_x += dx * speed
        self._accum_y += dy * speed

        # Extract integer pixels to move
        move_x = int(self._accum_x)
        move_y = int(self._accum_y)
        self._accum_x -= move_x
        self._accum_y -= move_y

        # Move one pixel at a time to avoid skipping tile centers
        steps_x = abs(move_x)
        steps_y = abs(move_y)
        sign_x = 1 if move_x > 0 else -1 if move_x < 0 else 0
        sign_y = 1 if move_y > 0 else -1 if move_y < 0 else 0

        total_steps = max(steps_x, steps_y)
        for _ in range(total_steps):
            if steps_x > 0:
                self.px += sign_x
                steps_x -= 1
            if steps_y > 0:
                self.py += sign_y
                steps_y -= 1

            # Check tile center after each pixel step
            if self.at_tile_center:
                self._handle_tile_center(maze)
                if not self.moving:
                    # Hit a wall mid-step: discard remaining sub-pixel accumulator
                    self._accum_x = 0.0
                    self._accum_y = 0.0
                    break

        # Tunnel wrap
        self._wrap_tunnel()

        # Advance animation
        self._advance_animation()

    def _handle_tile_center(self, maze) -> None:
        """Process direction changes when aligned with a tile center."""
        col, row = self.tile

        # Try queued direction first
        if self.queued_dir is not None and self.queue_timer > 0:
            qdx, qdy = DIRECTION_VECTORS[self.queued_dir]
            next_col = col + qdx
            next_row = row + qdy
            if maze.can_move(next_col, next_row):
                self.direction = self.queued_dir
                self.queued_dir = None
                self.queue_timer = 0
                self.moving = True
                return

            # Queued direction not available -- decrement timer
            self.queue_timer -= 1
            if self.queue_timer <= 0:
                self.queued_dir = None
                self.queue_timer = 0

        # Continue in current direction -- check if path is clear
        cdx, cdy = DIRECTION_VECTORS[self.direction]
        next_col = col + cdx
        next_row = row + cdy
        if not maze.can_move(next_col, next_row):
            # Blocked: stop and snap to tile center
            cx, cy = _tile_to_center(col, row)
            self.px = float(cx)
            self.py = float(cy)
            self._accum_x = 0.0
            self._accum_y = 0.0
            self.moving = False
        else:
            self.moving = True

    def _wrap_tunnel(self) -> None:
        """Wrap position when traveling through the tunnel.

        The tunnel spans the full width.  When Pac-Man exits one side, it
        reappears on the other.  We wrap once the center pixel crosses one
        full tile beyond the visible edge (so Pac-Man slides off-screen
        before popping in on the other side).
        """
        if self.px < -_HALF:
            self.px += LOGICAL_WIDTH + TILE_SIZE
        elif self.px >= LOGICAL_WIDTH + _HALF:
            self.px -= LOGICAL_WIDTH + TILE_SIZE

    def _advance_animation(self) -> None:
        """Tick the mouth animation timer."""
        self._anim_timer += 1
        if self._anim_timer >= 4:
            self._anim_timer = 0
            self._anim_frame = (self._anim_frame + 1) % 3

    # ------------------------------------------------------------------
    # Reset
    # ------------------------------------------------------------------

    def reset(self) -> None:
        """Reset Pac-Man to starting position and direction."""
        start_px, start_py = _tile_to_center(*PACMAN_START_TILE)
        self.px = float(start_px)
        self.py = float(start_py)
        self.direction = PACMAN_START_DIR
        self.queued_dir = None
        self.queue_timer = 0
        self.eating_pause = 0
        self.moving = True
        self._accum_x = 0.0
        self._accum_y = 0.0
        self._anim_frame = 0
        self._anim_timer = 0
        self._eating = False
        self._frightened = False
        self._update_speed()

    # ------------------------------------------------------------------
    # Drawing
    # ------------------------------------------------------------------

    def draw(self, surface: pygame.Surface) -> None:
        """Draw Pac-Man as a yellow circle with an animated mouth wedge."""
        cx = int(self.px)
        cy = int(self.py)
        radius = 7  # slightly smaller than half a tile for visual clarity

        # Mouth angle based on animation frame:
        # Frame 0: closed (full circle)
        # Frame 1: half open (~22 degree wedge)
        # Frame 2: fully open (~45 degree wedge)
        mouth_angles = [0, 22, 45]
        mouth_half = mouth_angles[self._anim_frame]

        if mouth_half == 0:
            # Closed mouth: draw full circle
            pygame.draw.circle(surface, PAC_YELLOW, (cx, cy), radius)
            return

        # Base angle in degrees for each direction (mouth opens toward direction)
        # pygame.draw.arc uses radians, 0 = right, counter-clockwise positive
        dir_base_angle = {
            Direction.RIGHT: 0,
            Direction.UP: 90,
            Direction.LEFT: 180,
            Direction.DOWN: 270,
        }

        base = dir_base_angle[self.direction]

        # Draw Pac-Man as a filled arc (pie shape) using polygon
        # Start and end angles of the "body" (everything except the mouth wedge)
        start_deg = base + mouth_half
        end_deg = base + 360 - mouth_half

        # Build polygon points: center + arc points
        num_segments = 30
        points = [(cx, cy)]  # center of pie
        for i in range(num_segments + 1):
            angle_deg = start_deg + (end_deg - start_deg) * i / num_segments
            angle_rad = math.radians(angle_deg)
            px = cx + radius * math.cos(angle_rad)
            py = cy - radius * math.sin(angle_rad)  # screen Y is inverted
            points.append((px, py))

        pygame.draw.polygon(surface, PAC_YELLOW, points)

    def draw_death(self, surface: pygame.Surface, frame: int, total_frames: int) -> None:
        """Draw Pac-Man death animation: mouth progressively opens to 360 degrees.

        Args:
            surface: Target surface to draw on.
            frame: Current frame of the death animation (0 = start).
            total_frames: Total number of frames in the death animation.
        """
        cx = int(self.px)
        cy = int(self.py)
        radius = 7

        if frame >= total_frames:
            # Animation complete -- don't draw anything
            return

        # Progress from 0.0 (just started) to 1.0 (fully open / disappeared)
        progress = frame / max(total_frames - 1, 1)

        # Mouth opening: start from current mouth angle and expand to 360 degrees
        # At progress 0: normal mouth angle (~45 degrees half-opening)
        # At progress 1: 180 degrees half-opening (full circle disappears)
        mouth_half = 45 + progress * 135  # 45 -> 180

        if mouth_half >= 180:
            # Fully disappeared
            return

        # Death animation always opens upward (mouth faces UP)
        base = 90  # UP direction

        start_deg = base + mouth_half
        end_deg = base + 360 - mouth_half

        # Build polygon points: center + arc
        num_segments = 30
        points = [(cx, cy)]
        for i in range(num_segments + 1):
            angle_deg = start_deg + (end_deg - start_deg) * i / num_segments
            angle_rad = math.radians(angle_deg)
            px = cx + radius * math.cos(angle_rad)
            py = cy - radius * math.sin(angle_rad)
            points.append((px, py))

        pygame.draw.polygon(surface, PAC_YELLOW, points)


# ------------------------------------------------------------------
# Module-level helpers
# ------------------------------------------------------------------

def _tile_to_center(col: int, row: int) -> tuple[int, int]:
    """Return center pixel coords for a tile.  Mirrors Maze.tile_to_pixel."""
    return col * TILE_SIZE + _HALF, row * TILE_SIZE + _HALF
