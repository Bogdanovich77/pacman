# 4-ghost-base: Implement Ghost base class with pathfinding

## Goal
Create the Ghost base class with movement system, one-tile lookahead AI, and programmatic rendering. Also create the pathfinding helper module.

## Context
Design doc §6 (Ghost AI — Movement Rules, Ghost Speed Table, Ghost Modes enum). See `/docs/research/pacman-pygame-design.md`.

## Approach
1. Create `world/pathfinding.py`:
   - `euclidean_distance(col1, row1, col2, row2)` → float
   - `choose_direction(current_pos, current_dir, target_tile, maze)` → Direction
     - Evaluate all 4 adjacent tiles (excluding reverse of current direction)
     - Filter out walls and ghost door (unless ghost can pass door)
     - Apply no-upward zone restriction (two tiles above ghost house)
     - Choose direction minimizing Euclidean distance to target
     - Tie-breaking: Up > Left > Down > Right
   - Direction enum or constants: UP, DOWN, LEFT, RIGHT
2. Create `entities/ghost.py`:
   - `GhostMode` enum: SCATTER, CHASE, FRIGHTENED, EATEN, HOUSE
   - `Ghost` base class:
     - Position as float (px, py) — same sub-pixel accumulator as Pac-Man
     - `mode` — current GhostMode
     - `direction` — current movement direction
     - `color` — set by subclass
     - `target_tile` — abstract property/method for subclasses to override
     - `scatter_target` — abstract, each ghost's corner tile
   - `update(dt, maze, pacman)`:
     - Get speed from settings based on mode and level
     - Apply tunnel speed reduction when on TUNNEL tile
     - Sub-pixel accumulation and integer pixel movement
     - At tile center: call pathfinding to choose next direction toward target
     - Handle tunnel wrap-around
   - `get_target(pacman)` — returns target tile based on current mode:
     - SCATTER → scatter_target
     - CHASE → subclass chase_target(pacman)
     - FRIGHTENED → handled differently (random, see ghost-modes task)
     - EATEN → ghost house entrance tile
   - No-reversal rule: exclude reverse of current direction from choices
3. Programmatic rendering (`draw(surface)`):
   - Ghost body: rounded rectangle or half-circle top + wavy bottom
   - Eyes: two white circles with colored pupils pointing in movement direction
   - Color from self.color attribute

## Files
- `world/pathfinding.py` — distance calc + direction choice (~60-80 lines)
- `entities/ghost.py` — Ghost base class + GhostMode enum (~180-250 lines)

## Acceptance Criteria
- [ ] Ghost navigates maze toward target tile using one-tile lookahead
- [ ] Tie-breaking follows Up > Left > Down > Right priority
- [ ] No-upward zones block upward movement at designated tiles
- [ ] Tunnel tiles reduce ghost speed
- [ ] Ghost cannot reverse direction (except when mode transitions force it)
- [ ] Ghost body renders with directional eyes

## Learnings
None yet.

## Notes
- No-upward zones: the two tiles directly above the ghost house entrance
- Ghost house entrance tile: approximately col 13-14, row 11
- Ghosts move at different speeds per mode — lookup from settings per level
- The base class should be abstract enough for subclasses to only override targeting
- HOUSE and EATEN modes have special behavior handled in separate tasks
