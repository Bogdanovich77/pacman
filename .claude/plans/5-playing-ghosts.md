# 5-playing-ghosts: Integrate ghosts into PlayingState

## Goal
Add all four ghosts to the PlayingState with proper update order, collision detection, and ghost eating mechanics.

## Context
Design doc §6 (Collision Detection — update order, tile-based collision), §7 (Ghost chain scoring). See `/docs/research/pacman-pygame-design.md`.

## Approach
1. Add ghost instances to PlayingState:
   - Create Blinky, Pinky, Inky, Clyde in `startup()`
   - Pass Blinky reference to Inky (needed for targeting)
   - Store in ordered list for update sequence
   - Initialize: Blinky outside house, others in house (HOUSE mode)
2. Update order in PLAYING phase:
   - Pac-Man moves first
   - Then Blinky → Pinky → Inky → Clyde move
   - After ALL moves: check collisions
3. Collision detection (tile-based):
   - For each ghost: if ghost and Pac-Man occupy same tile
   - If ghost is FRIGHTENED: ghost eating (see below)
   - If ghost is SCATTER or CHASE: trigger death (handled by later task, for now mark flag)
   - If ghost is EATEN or HOUSE: no collision
4. Power pellet effect:
   - When Pac-Man eats power pellet: call `enter_frightened()` on all ghosts
   - Ghosts in SCATTER/CHASE switch to FRIGHTENED
   - EATEN ghosts are NOT affected
   - Reset ghost chain counter to 0
5. Ghost eating (GHOST_EATEN play phase):
   - Add GHOST_EATEN to play_phase enum
   - On eating a frightened ghost:
     - Calculate chain score: [200, 400, 800, 1600][chain_index]
     - Increment chain_index
     - Set ghost to EATEN mode
     - Enter GHOST_EATEN phase: ~60 frames freeze
     - During freeze: Pac-Man invisible, other ghosts frozen, score popup at ghost position
     - After freeze: resume PLAYING, eaten ghost's eyes head to house
6. Ghost rendering:
   - Draw all ghosts after Pac-Man (ghosts render on top)
   - Each ghost draws based on its current mode (normal/frightened/eaten)
7. Wire ghost house release:
   - Call ghost house `on_pellet_eaten()` when Pac-Man eats a pellet
   - Release ghosts as counters are met

## Files
- `states/playing.py` — ghost integration (~150-200 lines added)

## Acceptance Criteria
- [ ] All 4 ghosts appear and move with correct AI
- [ ] Update order: Pac-Man → Blinky → Pinky → Inky → Clyde → collision
- [ ] Power pellet turns ghosts frightened
- [ ] Ghost eating awards chain scoring (200→400→800→1600)
- [ ] GHOST_EATEN phase freezes for ~1s with score popup
- [ ] EATEN ghosts not affected by power pellets
- [ ] Ghost house releases ghosts at correct dot counts

## Learnings
None yet.

## Notes
- Chain resets per power pellet (not per level)
- Ghost-Pacman collision is checked at final positions only (not along path)
- During GHOST_EATEN phase, Pac-Man is invisible but other ghosts continue their timer
- The death trigger from normal ghost collision will be a simple flag/callback for now; full death sequence comes in task 5-playing-death
