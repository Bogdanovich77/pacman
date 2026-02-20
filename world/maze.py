"""
maze.py -- Maze class: loads ASCII layout, provides tile queries, and
pre-renders wall/pellet surfaces.
"""

from __future__ import annotations

from pathlib import Path

import pygame

from settings import (
    TILE_SIZE,
    COLS,
    ROWS,
    LOGICAL_WIDTH,
    LOGICAL_HEIGHT,
    TUNNEL_ROW,
    # Tile type constants
    EMPTY,
    WALL,
    PELLET,
    POWER_PELLET,
    GHOST_DOOR,
    TUNNEL,
    # Colors
    BLACK,
    WHITE,
    MAZE_BLUE,
    PINKY_PINK,
    PELLET_COLOR,
)

# Mapping from ASCII characters to tile type integers
_CHAR_TO_TILE = {
    "#": WALL,
    ".": PELLET,
    "@": POWER_PELLET,
    "-": GHOST_DOOR,
    " ": EMPTY,
    "T": TUNNEL,
}

# Default layout path: world/maze_layout.txt relative to this file
_DEFAULT_LAYOUT = Path(__file__).resolve().parent / "maze_layout.txt"


class Maze:
    """Loads and manages the Pac-Man maze: tile data, pellet tracking,
    and pre-rendered wall surfaces."""

    # ------------------------------------------------------------------
    # Initialization
    # ------------------------------------------------------------------

    def __init__(self, layout_path: str | Path | None = None, headless: bool = False) -> None:
        layout_path = Path(layout_path) if layout_path else _DEFAULT_LAYOUT

        # Parse ASCII layout into a 2-D grid of tile type ints
        self.grid: list[list[int]] = []
        self._load_layout(layout_path)

        self.cols: int = COLS
        self.rows: int = ROWS

        # Pellet tracking: True where a pellet (regular or power) exists.
        # _original stores the initial state for reset_pellets().
        self._original_pellet_grid: list[list[bool]] = [
            [tile in (PELLET, POWER_PELLET) for tile in row]
            for row in self.grid
        ]
        self.pellet_grid: list[list[bool]] = [
            list(row) for row in self._original_pellet_grid
        ]

        self._total_pellets: int = sum(
            cell for row in self.pellet_grid for cell in row
        )

        # Pre-render wall surfaces (requires a pygame display)
        if not headless:
            self.wall_surface: pygame.Surface = self._render_walls(MAZE_BLUE)
            self.wall_surface_white: pygame.Surface = self._render_walls(WHITE)
        else:
            self.wall_surface = None  # type: ignore[assignment]
            self.wall_surface_white = None  # type: ignore[assignment]

    # ------------------------------------------------------------------
    # Layout loading
    # ------------------------------------------------------------------

    def _load_layout(self, path: Path) -> None:
        """Read the ASCII maze file and populate self.grid."""
        with open(path, "r") as f:
            lines = f.read().splitlines()

        if len(lines) != ROWS:
            raise ValueError(
                f"Maze layout must have {ROWS} rows, got {len(lines)}"
            )

        for r, line in enumerate(lines):
            # Pad short lines with spaces (trailing spaces may be stripped)
            line = line.ljust(COLS)
            if len(line) != COLS:
                raise ValueError(
                    f"Row {r} must have {COLS} columns, got {len(line)}"
                )
            row: list[int] = []
            for c, ch in enumerate(line):
                tile = _CHAR_TO_TILE.get(ch)
                if tile is None:
                    raise ValueError(
                        f"Unknown tile character '{ch}' at ({c}, {r})"
                    )
                row.append(tile)
            self.grid.append(row)

    # ------------------------------------------------------------------
    # Tile query methods
    # ------------------------------------------------------------------

    def get_tile(self, col: int, row: int) -> int:
        """Return the tile type at (col, row).

        Out-of-bounds on the tunnel row wraps around; other OOB returns WALL.
        """
        if row == TUNNEL_ROW:
            col = col % self.cols
        if 0 <= col < self.cols and 0 <= row < self.rows:
            return self.grid[row][col]
        return WALL

    def can_move(self, col: int, row: int) -> bool:
        """Return True if Pac-Man can move into (col, row).

        WALL and GHOST_DOOR block movement.  Tunnel row wraps around.
        """
        tile = self.get_tile(col, row)
        return tile not in (WALL, GHOST_DOOR)

    def can_move_ghost(self, col: int, row: int) -> bool:
        """Return True if a ghost can move into (col, row).

        Only WALL blocks ghosts; they can pass through the ghost house door.
        """
        tile = self.get_tile(col, row)
        return tile != WALL

    def is_tunnel(self, col: int, row: int) -> bool:
        """Return True if the tile at (col, row) is a tunnel tile."""
        return self.get_tile(col, row) == TUNNEL

    # ------------------------------------------------------------------
    # Coordinate conversion
    # ------------------------------------------------------------------

    @staticmethod
    def pixel_to_tile(px: float, py: float) -> tuple[int, int]:
        """Convert pixel coordinates to tile (col, row)."""
        return int(px) // TILE_SIZE, int(py) // TILE_SIZE

    @staticmethod
    def tile_to_pixel(col: int, row: int) -> tuple[int, int]:
        """Return the center pixel coordinates of tile (col, row)."""
        return col * TILE_SIZE + TILE_SIZE // 2, row * TILE_SIZE + TILE_SIZE // 2

    # ------------------------------------------------------------------
    # Pellet management
    # ------------------------------------------------------------------

    def has_pellet(self, col: int, row: int) -> bool:
        """Return True if a pellet (regular or power) exists at (col, row)."""
        if 0 <= col < self.cols and 0 <= row < self.rows:
            return self.pellet_grid[row][col]
        return False

    def eat_pellet(self, col: int, row: int) -> int | None:
        """Eat the pellet at (col, row).

        Returns the tile type (PELLET or POWER_PELLET) if one was present,
        or None if no pellet existed there.
        """
        if not self.has_pellet(col, row):
            return None
        self.pellet_grid[row][col] = False
        return self.grid[row][col]

    @property
    def pellets_remaining(self) -> int:
        """Count of pellets (regular + power) still on the board."""
        return sum(cell for row in self.pellet_grid for cell in row)

    def reset_pellets(self) -> None:
        """Restore all pellets to their original layout positions."""
        self.pellet_grid = [
            list(row) for row in self._original_pellet_grid
        ]

    # ------------------------------------------------------------------
    # Wall rendering (pre-rendered surfaces)
    # ------------------------------------------------------------------

    def _render_walls(self, wall_color: tuple[int, int, int]) -> pygame.Surface:
        """Create a pre-rendered surface with maze walls and the ghost door.

        Args:
            wall_color: RGB color for wall tiles.

        Returns:
            A converted Surface ready for fast blitting.
        """
        surface = pygame.Surface((LOGICAL_WIDTH, LOGICAL_HEIGHT))
        surface.fill(BLACK)

        for row in range(self.rows):
            for col in range(self.cols):
                tile = self.grid[row][col]
                x = col * TILE_SIZE
                y = row * TILE_SIZE

                if tile == WALL:
                    pygame.draw.rect(
                        surface, wall_color, (x, y, TILE_SIZE, TILE_SIZE)
                    )
                elif tile == GHOST_DOOR:
                    # Draw the ghost house door as a horizontal bar
                    door_y = y + TILE_SIZE // 2 - 1
                    pygame.draw.rect(
                        surface, PINKY_PINK, (x, door_y, TILE_SIZE, 3)
                    )

        return surface.convert()

    # ------------------------------------------------------------------
    # Drawing
    # ------------------------------------------------------------------

    def draw_walls(self, surface: pygame.Surface) -> None:
        """Blit the pre-rendered wall surface onto the target surface."""
        surface.blit(self.wall_surface, (0, 0))

    def draw_walls_white(self, surface: pygame.Surface) -> None:
        """Blit the white wall surface (used for level-clear flash)."""
        surface.blit(self.wall_surface_white, (0, 0))

    def draw_pellets(
        self,
        surface: pygame.Surface,
        power_pellet_visible: bool = True,
    ) -> None:
        """Draw all remaining pellets onto the target surface.

        Args:
            surface: The target surface to draw on.
            power_pellet_visible: Whether power pellets are currently visible
                (toggled externally for flashing effect).
        """
        pellet_radius = 2
        power_radius = 4

        for row in range(self.rows):
            for col in range(self.cols):
                if not self.pellet_grid[row][col]:
                    continue

                cx = col * TILE_SIZE + TILE_SIZE // 2
                cy = row * TILE_SIZE + TILE_SIZE // 2
                tile = self.grid[row][col]

                if tile == PELLET:
                    pygame.draw.circle(surface, PELLET_COLOR, (cx, cy), pellet_radius)
                elif tile == POWER_PELLET and power_pellet_visible:
                    pygame.draw.circle(surface, PELLET_COLOR, (cx, cy), power_radius)
