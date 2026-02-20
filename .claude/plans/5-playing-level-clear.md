# 5-playing-level-clear: Implement LEVEL_CLEAR phase and level transitions

## Goal
Add the level clear sequence: detect completion, flash animation, and full level reset with new difficulty.

## Context
Design doc §6 (Level Transition Reset), §3 (In-Play Sub-States — LEVEL_CLEAR). See `/docs/research/pacman-pygame-design.md`.

## Approach
1. Add LEVEL_CLEAR to play_phase enum in PlayingState
2. Trigger: when `maze.pellets_remaining == 0` after a pellet is eaten
   - Immediately set play_phase to LEVEL_CLEAR
3. LEVEL_CLEAR animation sequence:
   - **Freeze**: ~60 frames — all entities frozen in place
   - **Ghosts disappear**: ghosts stop rendering
   - **Maze flash**: alternate between normal blue walls and white walls ~4 times over ~120 frames
     - Create a white version of the wall surface (or tint the existing one)
     - Toggle between blue and white every ~15 frames
   - **Brief pause**: ~60 frames after flashing ends
4. Level transition reset:
   - Increment level number
   - Scatter/chase mode timer: restart from Phase 1 using new level's timing table
   - All ghosts return to starting positions:
     - Blinky: outside house, SCATTER mode
     - Pinky, Inky, Clyde: inside house, HOUSE mode
   - Cruise Elroy state cleared (based on new level's dot count)
   - Ghost dot counters reset to new level's thresholds
   - Personal counters active (NOT global counter)
   - Pac-Man: starting position (col 14, row 23), facing LEFT
   - Maze: reload pellet grid (all 244 pellets restored)
   - Fruit spawn counter reset (will spawn at 70 and 170 again)
5. New difficulty:
   - Look up new level in settings tables for: speeds, frightened duration, Elroy thresholds, fruit type
   - Level 21+ all use the same "21+" bracket
6. After reset: enter READY phase (120 frames / 2s with "READY!" text)

## Files
- `states/playing.py` — LEVEL_CLEAR phase, level reset (~100-150 lines added)

## Acceptance Criteria
- [ ] Level clears when pellets_remaining reaches 0
- [ ] Maze flashes blue/white ~4 times
- [ ] All ghosts reset to starting positions
- [ ] Scatter/chase timer restarts from Phase 1
- [ ] Cruise Elroy cleared
- [ ] Dot counters reset to new level thresholds (personal mode)
- [ ] New level uses correct difficulty from settings
- [ ] READY phase follows level reset

## Learnings
None yet.

## Notes
- The white wall surface can be created by copying the blue surface and filling with white
- Level 256+ should work fine (no kill screen — just reuse level 21+ settings)
- Fruit type changes per level from settings
- The level number is displayed in the HUD (fruit icons)
