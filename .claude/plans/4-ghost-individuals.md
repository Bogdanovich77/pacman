# 4-ghost-individuals: Implement Blinky, Pinky, Inky, Clyde targeting + Cruise Elroy

## Goal
Create all four ghost subclasses with unique chase targeting and implement Cruise Elroy speed mechanics for Blinky.

## Context
Design doc §6 (Ghost Personalities, Cruise Elroy). See `/docs/research/pacman-pygame-design.md`.

## Approach
1. Create `entities/blinky.py` — Blinky (Red):
   - `chase_target(pacman)` → Pac-Man's current tile (direct chase)
   - `scatter_target` → top-right corner (col 25, row -3 — outside playfield)
   - Color: BLINKY_RED from settings
   - **Cruise Elroy**: Override speed calculation
     - `elroy_level` property: 0 (off), 1 (first threshold), 2 (second threshold)
     - Check remaining pellet count against Elroy thresholds from settings
     - When Elroy active: use Elroy speed instead of normal ghost speed
     - When Elroy active during scatter phase: use chase target instead of scatter
     - `elroy_suspended` flag: set True on life loss, set False externally (when Clyde exits house)
   - Start position: outside ghost house (col 14, row 11)
2. Create `entities/pinky.py` — Pinky (Pink):
   - `chase_target(pacman)` → 4 tiles ahead of Pac-Man in facing direction
   - **UP overflow bug**: when Pac-Man faces UP, target is 4 tiles up AND 4 tiles left
   - `scatter_target` → top-left corner (col 2, row -3)
   - Color: PINKY_PINK
   - Start position: inside ghost house center
3. Create `entities/inky.py` — Inky (Cyan):
   - `chase_target(pacman, blinky)` → needs reference to Blinky
   - Calculate: 2 tiles ahead of Pac-Man → vector from Blinky to that point → double it
   - **UP overflow**: intermediate "2 ahead" has same UP bug (2 up + 2 left)
   - `scatter_target` → bottom-right corner (col 27, row 34)
   - Color: INKY_CYAN
   - Start position: inside ghost house left
4. Create `entities/clyde.py` — Clyde (Orange):
   - `chase_target(pacman)` → Pac-Man's tile if distance > 8 tiles, else own scatter corner
   - Distance measured as Euclidean between Clyde and Pac-Man tiles
   - `scatter_target` → bottom-left corner (col 0, row 34)
   - Color: CLYDE_ORANGE
   - Start position: inside ghost house right

## Files
- `entities/blinky.py` — Blinky + Cruise Elroy (~80-100 lines)
- `entities/pinky.py` — Pinky (~40-50 lines)
- `entities/inky.py` — Inky (~50-60 lines)
- `entities/clyde.py` — Clyde (~40-50 lines)

## Acceptance Criteria
- [ ] Blinky targets Pac-Man's current tile in chase mode
- [ ] Pinky targets 4 tiles ahead with UP overflow bug
- [ ] Inky uses Blinky-relative vector doubled with UP overflow
- [ ] Clyde switches between chase and scatter at 8-tile distance
- [ ] Scatter corners are outside the playfield (causes corner-looping)
- [ ] Cruise Elroy: Blinky speeds up at correct dot thresholds
- [ ] Cruise Elroy: Blinky ignores scatter when Elroy active
- [ ] Elroy suspension flag exists and can be toggled externally

## Learnings
None yet.

## Notes
- Scatter corners being outside the playfield is intentional — it causes ghosts to loop in their corner
- Inky needs a reference to Blinky — pass as parameter or store reference
- Cruise Elroy suspension/reactivation hooks are wired up in later tasks (death, house-release)
- Elroy thresholds from settings: e.g., Level 1: Elroy1 at 20 dots/80%, Elroy2 at 10 dots/85%
