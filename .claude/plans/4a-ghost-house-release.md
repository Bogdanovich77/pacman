# 4a-ghost-house-release: Ghost house bouncing and release mechanics

## Goal
Implement the ghost house: ghosts bounce inside while waiting, and exit based on dot counters or backup timer.

## Context
Design doc §6 (Ghost House Release — personal dot counters, global counter, counter transitions, backup timer). See `/docs/research/pacman-pygame-design.md`.

## Approach
1. HOUSE mode behavior in Ghost base class:
   - Ghosts in house bob up and down (oscillate Y position within house area)
   - House area: roughly rows 12-16, cols 10-17 in the maze
   - Movement: simple up/down oscillation at slow speed within confined area
   - Exit sequence: ghost moves up through the ghost door to outside position
2. Personal dot counter system:
   - Each ghost has a `personal_dot_limit` per level from settings
   - Pinky: 0 (exits immediately), Inky: 30 (L1, decreases), Clyde: 60 (L1, decreases)
   - By level 3+, all ghosts have 0 limit (exit immediately)
   - Counter increments when Pac-Man eats a pellet (NOT power pellet)
   - When ghost's counter reaches its limit → ghost exits house
   - Release order: Pinky → Inky → Clyde (only the "next in line" ghost's counter increments)
3. Global counter (after life loss):
   - On life loss: system switches to global counter mode
   - Global counter starts at 0, increments on pellet eaten
   - Pinky exits at 7, Inky at 17, Clyde at 32
   - When Clyde exits at 32: revert to personal counter system
   - If another life is lost while global counter active: reset to 0
4. Backup timer:
   - If no pellet eaten for 4s (L1-4) or 3s (L5+): force-release next ghost
   - Timer resets each time a pellet is eaten
   - "Next ghost" follows release order: Pinky → Inky → Clyde
5. Provide methods for PlayingState integration:
   - `on_pellet_eaten()` → increment appropriate counter, check releases
   - `on_life_lost()` → switch to global counter
   - `get_next_release()` → which ghost exits next, if any

## Files
- `entities/ghost.py` — HOUSE mode behavior, counter logic (~120-160 lines added)

## Acceptance Criteria
- [ ] Ghosts bounce up/down while in house
- [ ] Personal counters increment on pellet eaten in correct order
- [ ] Ghosts exit at correct personal dot thresholds per level
- [ ] Global counter activates on life loss with correct thresholds
- [ ] Counter reverts to personal when Clyde exits at global 32
- [ ] Backup timer force-releases after 4s/3s of no pellets eaten
- [ ] Release order is always Pinky → Inky → Clyde

## Learnings
None yet.

## Notes
- Blinky is never in the house (always starts outside)
- The personal counter only increments for the "preferred" ghost (next in release order)
- Ghost door: ghosts can pass through it when exiting/entering house, but not during normal movement
- The counter/release system could be a separate manager class or methods on a GhostHouse helper
