# 4-ghost-modes: Implement scatter/chase timer and frightened mode

## Goal
Add the mode timing system that cycles ghosts between scatter and chase, plus frightened mode with seeded random movement.

## Context
Design doc §6 (Mode Timing Schedule, Frightened Mode Duration, Frightened Mode Re-Activation). See `/docs/research/pacman-pygame-design.md`.

## Approach
1. Mode timer system (add to Ghost base or separate manager class):
   - 8-phase schedule: alternating scatter/chase with durations from settings per level bracket
   - `mode_timer` tracks elapsed time in current phase
   - `mode_phase_index` tracks which of the 8 phases we're in
   - When timer expires: advance to next phase, switch all ghosts between SCATTER↔CHASE
   - On mode transition: force all active (non-HOUSE, non-EATEN) ghosts to reverse direction
   - **Timer pause**: timer does NOT advance during FRIGHTENED mode; resumes on frightened end
2. Frightened mode:
   - Triggered by power pellet (external call)
   - All non-EATEN ghosts switch to FRIGHTENED
   - All frightened ghosts reverse direction immediately
   - Movement: random direction at each intersection using `self.rng` (dedicated `random.Random(seed)`)
   - Speed: frightened speed from settings
   - Duration: from settings per level (0s for levels 17, 19+)
   - `frightened_timer` counts down
   - Flashing: near end of duration, alternate blue/white every few frames
     - Number of flashes from settings table
     - Flash starts at `2 * flashes / 6` seconds before end (roughly)
3. Frightened re-activation (second power pellet while frightened):
   - Reset `frightened_timer` to full duration
   - All still-frightened ghosts reverse direction again
   - Ghost chain score multiplier resets to 200 (chain is per power pellet)
   - EATEN ghosts are NOT affected (don't become frightened)
4. Frightened rendering:
   - Blue body + simple scared face (wavy mouth, white eyes)
   - Flashing: alternate between blue and white body
5. Mode restoration after frightened ends:
   - Each ghost returns to whatever mode the timer says (SCATTER or CHASE)
   - Timer was paused so it continues from where it left off

## Files
- `entities/ghost.py` — mode timer logic, frightened behavior additions (~150-200 lines added)

## Acceptance Criteria
- [ ] Scatter/chase phases transition at correct durations per level
- [ ] Mode transitions force direction reversal for active ghosts
- [ ] Timer pauses during frightened, resumes after
- [ ] Frightened mode uses seeded RNG for random direction
- [ ] Frightened duration matches settings per level (including 0s levels)
- [ ] Flashing starts before frightened expires with correct flash count
- [ ] Re-activation resets timer and reverses, EATEN ghosts unaffected

## Learnings
None yet.

## Notes
- The seeded RNG instance should be passed in or created per game (not global random)
- Phase 4 chase at levels 2+ is essentially permanent (scatter 4 is 1/60s)
- Frightened rendering is distinct from normal ghost rendering — need mode check in draw()
- When frightened duration is 0s, ghosts still reverse direction but immediately return to normal mode
