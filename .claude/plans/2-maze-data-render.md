# 2-maze-data-render: Create Maze class with ASCII loading, tile queries, and wall rendering

## Goal
Implement the maze system: load the classic 28x31 ASCII layout, provide tile queries for movement, and pre-render walls to a static surface.

## Context
Design doc §4 (Maze System — Map Representation, Tile Types, Collision Detection, Tunnel Wrap-Around, Rendering). See `/docs/research/pacman-pygame-design.md`.

## Approach
1. Create `world/maze_layout.txt` — the classic 28x31 Pac-Man maze in ASCII:
   - `#` wall, `.` pellet, `@` power pellet, `-` ghost door, ` ` empty, `T` tunnel
   - Row 14 contains tunnel tiles at left/right edges
   - 244 total pellets (240 regular + 4 power pellets)
2. Create `world/maze.py` with `Maze` class:
   - `__init__()`: load layout file, parse into 2D grid of tile type ints
   - Tile type constants: EMPTY=0, WALL=1, PELLET=2, POWER_PELLET=3, GHOST_DOOR=4, TUNNEL=5
   - `get_tile(col, row)` → tile type int
   - `can_move(col, row)` → bool (False for WALL and GHOST_DOOR, handles tunnel row)
   - `can_move_ghost(col, row)` → bool (False for WALL only — ghosts can pass through door)
   - Track tunnel row for wrap-around logic
   - `pixel_to_tile(px, py)` → (col, row) conversion
   - `tile_to_pixel(col, row)` → (px, py) center of tile
3. Pellet grid: separate boolean array tracking which pellets remain
   - Initialize from layout (True where pellet/power_pellet exists)
   - `eat_pellet(col, row)` → sets to False, returns pellet type
   - `pellets_remaining` property
4. Pre-render wall surface:
   - Create Surface at LOGICAL_WIDTH × LOGICAL_HEIGHT
   - Draw walls using pygame.draw: blue rectangles/lines for wall segments
   - Draw ghost house door as short horizontal line
   - This surface is static — created once per level load
5. Pellet rendering method:
   - Draw remaining pellets as small circles on top of background each frame
   - Use `fblits()` or batch drawing for performance

## Files
- `world/maze_layout.txt` — 28x31 ASCII maze (~31 lines)
- `world/maze.py` — Maze class (~200-280 lines)

## Acceptance Criteria
- [ ] Maze loads from file with correct 28x31 dimensions
- [ ] `can_move()` returns False for walls, True for empty/pellet/tunnel tiles
- [ ] Tunnel row (14) allows movement through edges
- [ ] Wall surface renders recognizable blue maze
- [ ] Pellet count starts at 244 and decrements on eat
- [ ] `pixel_to_tile()` and `tile_to_pixel()` are inverse operations

## Learnings
None yet.

## Notes
- The classic Pac-Man maze layout is well-documented; use the standard layout
- Wall rendering with pygame.draw: draw filled rectangles for wall tiles, or use line segments for a more authentic look
- Ghost house is roughly centered: cols 10-17, rows 12-16
- Power pellets at 4 specific positions (corners of the maze)
- The wall surface uses `convert()` after creation for fast blitting
