# 5-playing-death: Implement DEATH play phase and life loss

## Goal
Add the death sequence: freeze, animation, life loss, counter reset, game over transition, and extra life logic.

## Context
Design doc §3 (In-Play Sub-States — DEATH), §6 (Ghost House Release — global counter on life loss), §7 (Extra life at 10,000). See `/docs/research/pacman-pygame-design.md`.

## Approach
1. Add DEATH to play_phase enum in PlayingState
2. Death trigger:
   - When collision detected with non-frightened ghost in PLAYING phase
   - Set play_phase to DEATH, initialize death sequence timer
3. DEATH sequence (3 sub-phases within DEATH):
   - **Freeze**: ~60 frames (1s) — all entities frozen, everything visible
   - **Ghost disappear + death animation**: ghosts stop rendering, Pac-Man plays death animation
     - Death animation: 10 frames at 6fps = ~100 frames total (~1.67s)
     - Non-looping animation (use Animator or simple frame counter)
     - Pac-Man "deflates" upward regardless of facing direction
     - For v1 with programmatic rendering: shrinking circle or mouth opening to full 360°
   - **Post-death**: brief pause, then either restart or game over
4. Life loss handling:
   - Decrement lives
   - Switch ghost house to global dot counter mode
   - Suspend Cruise Elroy (set blinky.elroy_suspended = True)
   - Preserve pellet state (dots already eaten stay eaten)
   - Reset ghost positions to starting positions
   - Reset Pac-Man to starting position
5. After death sequence:
   - If lives > 0: transition to READY phase (60 frames / 1s)
   - If lives == 0: set done=True, next_state="game_over", pass score/level/high_score in persist
6. Extra life at 10,000 points:
   - Track `extra_life_awarded` boolean flag
   - When score crosses 10,000 and not yet awarded: increment lives, set flag
   - Play extra life sound (if available)
   - One only — no further extra lives at higher scores

## Files
- `states/playing.py` — DEATH phase, life loss logic (~100-150 lines added)

## Acceptance Criteria
- [ ] Death triggers on non-frightened ghost collision
- [ ] Freeze phase: ~1s all entities visible and frozen
- [ ] Death animation plays (~1.67s)
- [ ] Lives decrement after death
- [ ] Ghost house switches to global counter on life loss
- [ ] Cruise Elroy suspended on life loss
- [ ] Pellet state preserved across deaths
- [ ] Game over triggers at 0 lives with score in persist
- [ ] Extra life awarded once at 10,000 points

## Learnings
None yet.

## Notes
- The death animation with programmatic rendering: progressively open Pac-Man's mouth to 360° (full circle disappearing)
- Ghost positions reset but pellet grid does NOT reset on death
- The global counter resets to 0 if a second life is lost while it's already active
- Extra life sound plays on channel 5
