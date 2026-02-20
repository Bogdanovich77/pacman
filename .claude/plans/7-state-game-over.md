# 7-state-game-over: Create GameOverState with high score entry

## Goal
Implement the game over screen with "GAME OVER" display and arcade-style 3-character initials entry for high scores.

## Context
Design doc §11 (Resolved Decisions — High Score System). See `/docs/research/pacman-pygame-design.md`.

## Approach
1. Create `states/game_over.py` with `GameOverState(GameState)`:
   - `startup(persistent)`: receive score, level from persist dict
   - Check if score qualifies for top 10 high scores
2. Display phases:
   - **Phase 1 — Game Over**: "GAME OVER" text centered, displayed for ~2s
   - **Phase 2 — Score Entry** (if qualifies): initials entry UI
   - **Phase 3 — High Score Table**: display updated top 10
   - On Enter in phase 3: set done=True, next_state="title"
3. Initials entry UI:
   - 3 character positions, initialized to "AAA"
   - Current position highlighted/blinking
   - Up arrow: cycle character forward (A→B→...→Z→A)
   - Down arrow: cycle character backward (Z→Y→...→A→Z)
   - Right arrow: move to next position
   - Left arrow: move to previous position
   - Enter: confirm and save score
   - Display: "ENTER YOUR INITIALS" header, 3 large characters with cursor
4. Score saving:
   - On confirm: save {"name": initials, "score": score, "level": level} via high_scores module
   - Transition to phase 3 (high score table display)
5. If score doesn't qualify:
   - Skip phase 2, go directly from phase 1 to phase 3
6. Pre-render text surfaces in startup(), not per-frame

## Files
- `states/game_over.py` — GameOverState (~150-200 lines)

## Acceptance Criteria
- [ ] "GAME OVER" displays for ~2s
- [ ] Initials entry appears if score qualifies for top 10
- [ ] Up/Down arrows cycle A-Z per character position
- [ ] Left/Right arrows move between positions
- [ ] Enter confirms and saves score
- [ ] High score table displays after entry
- [ ] Returns to title on final Enter
- [ ] Skips entry if score doesn't qualify

## Learnings
None yet.

## Notes
- The persist dict from PlayingState should include: score, level, and optionally the high_scores list
- Character cycling wraps: A↔Z
- Pre-render alphabet characters at startup for fast display
- The high score table format matches the title screen display
