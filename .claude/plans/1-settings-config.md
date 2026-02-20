# 1-settings-config: Create settings.py with all game constants and data tables

## Goal
Create the single source of truth for all game constants, eliminating magic numbers from game code.

## Context
Design doc sections: §2 (Game Loop & Timing), §4 (Maze System), §5 (Pac-Man Movement speed tables), §6 (Ghost AI — speed tables, mode timing, Cruise Elroy, frightened durations, ghost house thresholds), §7 (Scoring), §10 (Color Palette). See `/docs/research/pacman-pygame-design.md`.

## Approach
1. Create all package `__init__.py` files first (core/, states/, entities/, world/, ui/)
2. Create `settings.py` with sections organized by system:
   - Display: TILE_SIZE=16, COLS=28, ROWS=31, LOGICAL_WIDTH=448, LOGICAL_HEIGHT=576, FPS=60
   - Timing: FIXED_DT=1/60, MAX_FRAME_TIME=0.25
   - Colors: BLACK, MAZE_BLUE, PAC_YELLOW, BLINKY_RED, PINKY_PINK, INKY_CYAN, CLYDE_ORANGE, GHOST_SCARED, PELLET_COLOR
   - Pac-Man speed table: dict keyed by level bracket → (normal%, eating%)
   - Ghost speed table: dict keyed by level bracket → (normal%, tunnel%, frightened%, eaten%)
   - Scatter/chase timing: list of (mode, duration) tuples per level bracket
   - Frightened duration table: dict level → (seconds, flashes)
   - Cruise Elroy thresholds: dict level bracket → (elroy1_dots, elroy1_speed, elroy2_dots, elroy2_speed)
   - Ghost house release thresholds: personal counters per level, global counter values
   - Fruit table: list of (name, score, level_range)
   - Scoring: PELLET_SCORE=10, POWER_PELLET_SCORE=50, GHOST_CHAIN=[200,400,800,1600], EXTRA_LIFE_SCORE=10000
3. Use tuples/frozen data where possible for immutability
4. Add helper function `get_level_bracket(level)` to map level number to the correct table bracket

## Files
- `settings.py` — all constants and data tables (~250-300 lines)
- `core/__init__.py` — empty
- `states/__init__.py` — empty
- `entities/__init__.py` — empty
- `world/__init__.py` — empty
- `ui/__init__.py` — empty

## Acceptance Criteria
- [ ] `from settings import *` works without error
- [ ] All speed tables match design doc values exactly
- [ ] All timing tables match design doc values exactly
- [ ] No magic numbers — every gameplay value has a named constant
- [ ] Level bracket lookup returns correct values for levels 1, 2, 5, 21

## Learnings
None yet.

## Notes
- Speed percentages are stored as floats (0.80 = 80%). Base speed is ~75.76 px/sec.
- Frightened durations: level 17 and 19+ have 0s duration (ghosts don't turn blue)
- Scatter/chase phase 4 at levels 2+ has 1/60s scatter (effectively instant)
- The design doc has exact values for all tables — transcribe precisely
