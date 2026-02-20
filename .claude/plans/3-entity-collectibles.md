# 3-entity-collectibles: Create Pellet, PowerPellet, and Fruit entities

## Goal
Implement all collectible entities: regular pellets, power pellets with flashing, and fruit with timer and level-based types.

## Context
Design doc §4 (Rendering — pellet grid, power pellet flashing), §7 (Scoring — fruit table, fruit timing). See `/docs/research/pacman-pygame-design.md`.

## Approach
1. Create `entities/pellet.py`:
   - `Pellet` class: position (tile col, row), PELLET_SCORE from settings
   - `draw(surface)`: small circle (2-3px radius) in PELLET_COLOR
   - `PowerPellet` class: position, POWER_PELLET_SCORE from settings
   - Flashing: `visible` flag toggled every 10 frames (~6Hz blink rate)
   - `update()`: increment frame counter, toggle visibility
   - `draw(surface)`: larger circle (4-5px radius) when visible
2. Create `entities/fruit.py`:
   - `Fruit` class: position (below ghost house), fruit_type, score, timer
   - Constructor takes level → looks up fruit type and score from settings
   - `update()`: decrement timer; when expired, mark as done
   - Timer: ~540-600 frames (9-10 seconds at 60fps)
   - `draw(surface)`: colored shape per type using pygame.draw
     - Cherry: red circle, Strawberry: pink triangle, Orange: orange circle
     - Apple: green circle, Melon: green oval, Galaxian: blue diamond
     - Bell: yellow trapezoid, Key: white rectangle
   - `active` property: True while timer > 0 and not eaten

## Files
- `entities/pellet.py` — Pellet + PowerPellet (~60-80 lines)
- `entities/fruit.py` — Fruit (~60-80 lines)

## Acceptance Criteria
- [ ] Pellets render as small dots at tile centers
- [ ] Power pellets flash on/off at ~6Hz (toggle every 10 frames)
- [ ] Fruit renders different shape/color per type
- [ ] Fruit timer counts down and marks inactive when expired
- [ ] Correct score values per fruit type match design doc

## Learnings
None yet.

## Notes
- Fruit shapes can be simple for v1 — just colored circles/polygons with pygame.draw
- The pellet grid (boolean tracking) lives in Maze, not in pellet entities
- Power pellet positions are at the 4 corners of the maze
