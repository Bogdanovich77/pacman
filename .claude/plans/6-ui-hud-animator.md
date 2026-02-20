# 6-ui-hud-animator: Create HUD and Animator utility

## Goal
Implement the heads-up display (score, lives, level indicator) and the Animator class for sprite frame cycling.

## Context
Design doc §8 (Animation — Animator Class), CLAUDE.md (UI section). HUD occupies the 5 rows below the 31-row playfield. See `/docs/research/pacman-pygame-design.md`.

## Approach
1. Create `ui/animator.py` — Animator class:
   - Constructor: takes list of frames, frame_duration (in ticks), loop=True
   - `update()`: advance frame counter, cycle to next frame
   - `current_frame` property: returns current frame index
   - `finished` property: True when non-looping animation has played through
   - `reset()`: restart from frame 0
   - Frames can be anything (surface references, draw parameter tuples, etc.)
2. Create `ui/hud.py` — HUD class:
   - Constructor: pre-render all static text surfaces at init time
     - "1UP" label, "HIGH SCORE" label, digit surfaces (0-9)
     - Use loaded font or pygame default if font unavailable
   - `update(score, high_score, lives, level)`: update displayed values
   - Score display:
     - "1UP" label at top-left area, score below it
     - "HIGH SCORE" label at top-center, high score value below it
     - Compose score from pre-rendered digit surfaces (not font.render per frame)
   - Lives display:
     - Bottom-left of screen: small Pac-Man icons (using pygame.draw)
     - Show `lives - 1` icons (current life not shown)
     - Max ~5 displayed
   - Level indicator:
     - Bottom-right of screen: fruit icons for current level
     - Show the current level's fruit type (small colored circle/shape)
     - Show up to 7 recent fruit types for levels 8+
   - `draw(surface)`: blit all HUD elements to the screen

## Files
- `ui/animator.py` — Animator class (~50-60 lines)
- `ui/hud.py` — HUD class (~150-200 lines)

## Acceptance Criteria
- [ ] Animator cycles frames at configured speed
- [ ] Non-looping animator stops and reports finished
- [ ] Animator.reset() restarts from beginning
- [ ] HUD displays score that updates in real-time
- [ ] HUD shows lives as Pac-Man icons
- [ ] HUD shows level indicator fruit icons
- [ ] No font.render() or Surface creation in draw() — all pre-rendered

## Learnings
None yet.

## Notes
- HUD area: rows 31-35 (below the 31-row playfield), plus score labels at top
- Actually in arcade Pac-Man, score is at TOP of screen and lives/fruit at BOTTOM
- Digit surfaces: render "0"-"9" once at startup, compose any number by blitting digits
- Lives display: subtract 1 (don't show the "current" life)
- For programmatic fruit icons: reuse the same shape-drawing logic from fruit.py
