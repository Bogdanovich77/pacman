# 5-playing-core: Create basic PlayingState with Pac-Man, pellets, and fruit

## Goal
Implement the PlayingState that orchestrates core gameplay: maze, Pac-Man, pellets, fruit, scoring, and the READY/PLAYING phases.

## Context
Design doc §3 (In-Play Sub-States — READY, PLAYING), §7 (Scoring, Fruit Timing). See `/docs/research/pacman-pygame-design.md`.

## Approach
1. Create `states/playing.py` with `PlayingState(GameState)`:
   - Import and use Maze, PacMan, Pellet, PowerPellet, Fruit
   - `play_phase` enum: READY, PLAYING (more phases added in later tasks)
   - `startup(persistent)`: create maze, pac-man, pellet list from maze layout, init score/lives/level
2. READY phase:
   - Display "READY!" text centered on maze
   - All entities frozen (no updates)
   - Duration: 120 frames (2s) at level start, 60 frames (1s) after life loss
   - After timer: transition to PLAYING phase
3. PLAYING phase:
   - Update Pac-Man (movement, input handling)
   - Check pellet eating: if Pac-Man's tile has a pellet in pellet grid
     - Regular pellet: +10 score, eating pause 1 frame, increment dot counter
     - Power pellet: +50 score, eating pause 3 frames
   - Track `pellets_eaten` count
   - Fruit spawning: create Fruit at 70 and 170 pellets eaten
   - Fruit update: decrement timer, check Pac-Man collision for scoring
   - Route keyboard input to Pac-Man
   - Pause: push "paused" state on Escape/P key
4. State integration:
   - Register as "playing" state in Game's StateManager
   - `persist` dict carries: score, lives, level between states
   - `draw(surface)`: blit maze background, draw pellets, draw entities, draw HUD area
5. `from_snapshot(cls, snapshot_dict)` classmethod:
   - Constructs a PlayingState from a dictionary (for testing)
   - Accepts: maze_state, pacman_pos, score, level, pellet_grid, lives
   - Returns a fully initialized PlayingState mid-game

## Files
- `states/playing.py` — PlayingState (~250-300 lines)

## Acceptance Criteria
- [ ] Game shows "READY!" for 2s then transitions to gameplay
- [ ] Pac-Man moves and eats pellets, score increments correctly
- [ ] Power pellets give 50 points and 3-frame pause
- [ ] Fruit spawns at 70 and 170 pellets eaten, despawns after 9-10s
- [ ] Fruit awards correct score per level when eaten
- [ ] Escape/P pushes paused state
- [ ] `from_snapshot()` creates valid mid-game state for testing

## Learnings
None yet.

## Notes
- HUD drawing can be placeholder for now (just score text) — full HUD comes in task 6-ui-hud-animator
- Ghost integration comes in the next task (5-playing-ghosts)
- The READY phase text should be pre-rendered, not created per-frame
- Pellet grid lives in Maze; PlayingState calls maze.eat_pellet() and reads maze.pellets_remaining
- Fruit position: typically row 17, col 13-14 (below ghost house)
