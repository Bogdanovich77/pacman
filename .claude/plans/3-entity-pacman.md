# 3-entity-pacman: Implement Pac-Man movement and input buffering

## Goal
Create the Pac-Man entity with authentic arcade movement: sub-pixel accumulator, input buffering with 8-frame expiry, and tile-center direction changes.

## Context
Design doc §5 (Pac-Man Movement — Grid-Based with Input Buffering, Sub-Pixel Speed Accumulator, speed tables). See `/docs/research/pacman-pygame-design.md`.

## Approach
1. Create `entities/pacman.py` with `PacMan` class:
   - Position as float (px, py) for sub-pixel accumulation
   - `direction` (current) and `queued_dir` (buffered input)
   - `queue_timer` — counts down from 8 frames on keypress
   - `speed` — looked up from settings based on level and eating state
   - `eating_pause` — frame counter (1 for pellet, 3 for power pellet)
2. Movement system (`update(dt, maze)`):
   - If `eating_pause > 0`: decrement and skip movement
   - Calculate speed: `pixels_per_tick = base_speed * speed_percent * FIXED_DT`
   - Add to position accumulator, move by integer pixels
   - At tile center (pixel_pos % TILE_SIZE == 0):
     - Try queued direction first: if `can_move()` in queued dir, commit turn, clear queue
     - If queue fails, decrement `queue_timer`; expire at 0
     - If continuing current direction: check `can_move()`; stop if blocked
   - 180-degree reversal: always allowed immediately, even mid-tile
3. Input handling (`handle_input(direction)`):
   - Store in `queued_dir`, reset `queue_timer` to 8
   - If exact opposite of current direction: apply immediately (180 reversal)
4. Programmatic rendering (`draw(surface)`):
   - Yellow circle (radius ~7px for 16px tile)
   - Triangular mouth wedge: use `pygame.draw.arc()` or polygon cutout
   - Rotate mouth direction based on current facing
   - Mouth animation: cycle open angle (0°→45°→0° at ~8fps)
5. Start position: column 14, row 23 (center-bottom of maze), facing LEFT

## Files
- `entities/pacman.py` — PacMan class (~200-250 lines)

## Acceptance Criteria
- [ ] Pac-Man moves smoothly through maze corridors
- [ ] Direction changes only occur at tile centers
- [ ] Input buffer persists for exactly 8 frames then expires
- [ ] 180-degree reversal works immediately mid-tile
- [ ] Eating pause: 1 frame for pellet, 3 frames for power pellet
- [ ] Speed matches settings table for current level

## Learnings
None yet.

## Notes
- Base speed ~75.76 px/sec = TILE_SIZE * COLS / (28 * FIXED_DT) approximately
- The sub-pixel accumulator prevents speed drift over time
- Mouth animation can be simple for v1: just alternate between open/closed states
- Pac-Man should stop when hitting a wall (not slide along it)
