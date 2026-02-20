# 4b-ghost-eaten: Implement eaten mode (eyes returning to house)

## Goal
Add EATEN mode behavior: eyes-only rendering and high-speed pathfinding back to the ghost house entrance.

## Context
Design doc §6 (Ghost Modes — EATEN, Ghost Speed Table — eaten ~150%). See `/docs/research/pacman-pygame-design.md`.

## Approach
1. EATEN mode behavior in Ghost base class:
   - Triggered when Pac-Man eats a frightened ghost (external call sets mode to EATEN)
   - Speed: ~150% of base speed (fast eyes returning to house)
   - Target tile: ghost house entrance (approximately col 13-14, row 11)
   - Uses same one-tile lookahead pathfinding as other modes
   - Can pass through ghost door (use `can_move_ghost()` instead of `can_move()`)
2. Re-entry sequence:
   - When eyes reach house entrance tile: transition to entering animation
   - Move down through ghost door into house area
   - Once inside house: switch to HOUSE mode briefly, then prepare to exit
   - On re-exit: return to current scatter/chase mode (whatever the timer says)
3. Rendering in EATEN mode:
   - Eyes only: two white circles with directional colored pupils
   - No body drawn
   - Same eye direction logic as normal ghost rendering
4. Interaction rules:
   - EATEN ghosts are NOT affected by power pellets (don't become frightened)
   - EATEN ghosts do NOT collide with Pac-Man
   - EATEN ghosts ignore scatter/chase mode transitions (stay EATEN until reaching house)

## Files
- `entities/ghost.py` — EATEN mode behavior and rendering (~60-80 lines added)

## Acceptance Criteria
- [x] Eaten ghost moves at ~150% speed toward house entrance
- [x] Ghost renders as eyes-only when eaten
- [x] Eyes direction matches movement direction
- [x] Ghost can pass through ghost door when eaten
- [x] Ghost re-enters house and transitions back to normal mode
- [x] Eaten ghosts ignore frightened mode and Pac-Man collisions

## Learnings
- Most EATEN mode behavior was already implemented in the base Ghost class (speed, targeting, rendering, pathfinding with door access, mode transition guards).
- The missing piece was the house re-entry sequence: detecting arrival at the door tile, descending into the house interior, and switching to HOUSE mode.
- Used a `_entering_house` flag on Ghost to track the descent phase, keeping the ghost in EATEN mode (eyes-only rendering) during the descent.
- Added `GhostHouse.accept_returning_ghost()` to register re-entered ghosts for bounce animation and release management.

## Notes
- The ghost house entrance tile should be a constant in settings or maze
- Re-entry animation: ghost moves down from entrance row into the house area
- After re-entering, the ghost may briefly stay in HOUSE mode before releasing again
- The re-entry logic needs to coordinate with ghost-house-release for proper sequencing
