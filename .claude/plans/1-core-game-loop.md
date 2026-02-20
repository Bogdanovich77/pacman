# 1-core-game-loop: Implement Game class with fixed timestep loop and display

## Goal
Create the main entry point and Game class that drives the fixed-timestep game loop, display, and state management integration.

## Context
Design doc §2 (Game Loop & Timing, Display Scaling, Display Setup). See `/docs/research/pacman-pygame-design.md`.

## Approach
1. Create `core/game.py` with `Game` class:
   - Constructor takes `headless=False` parameter
   - If not headless: init pygame, create display (448x576, SCALED|RESIZABLE, vsync=1), init mixer
   - If headless: skip display and mixer init entirely
   - Create clock, accumulator=0.0, running flag
   - Create StateManager instance and register states
2. Implement `run()` method with main loop:
   - `real_dt = clock.tick(120) / 1000.0`
   - `accumulator += min(real_dt, MAX_FRAME_TIME)`
   - `while accumulator >= FIXED_DT: update(FIXED_DT); accumulator -= FIXED_DT`
   - Event handling via `pygame.event.get()` (clear queue every frame)
   - Render + `pygame.display.flip()`
3. Implement `tick()` method for testing:
   - Advances exactly one FIXED_DT step
   - Calls update(FIXED_DT)
   - Returns current state info (for test assertions)
4. Create `main.py` entry point:
   - Init pygame
   - Create Game instance
   - Call game.run()
   - Cleanup on exit

## Files
- `main.py` — entry point (~20 lines)
- `core/game.py` — Game class (~100-130 lines)

## Acceptance Criteria
- [ ] `python main.py` opens a window at 448x576
- [ ] Game loop runs at ~60Hz logic updates
- [ ] `Game(headless=True)` runs without creating a display or mixer
- [ ] `game.tick()` advances one fixed step and returns state
- [ ] Window is resizable with nearest-neighbor upscaling

## Learnings
None yet.

## Notes
- The Game class should integrate with StateManager but can use a placeholder state initially
- clock.tick(120) caps the polling rate, not the logic rate — the accumulator ensures 60Hz
- Event queue MUST be cleared every frame to prevent OS "not responding"
- StateManager integration: Game owns the StateManager, calls its update/draw/get_event
