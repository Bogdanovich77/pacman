# 9-testing-harness: Implement test infrastructure and key tests

## Goal
Create the test infrastructure (headless validation, injectable state, seeded RNG) and write key regression tests for ghost AI and scoring.

## Context
Design doc §11 (Resolved Decisions — Testability Architecture). See `/docs/research/pacman-pygame-design.md`.

## Approach
1. Create test directory structure:
   - `tests/__init__.py`
   - `tests/conftest.py` — shared fixtures
   - `tests/test_ghost_targeting.py`
   - `tests/test_gameplay.py`
2. Shared fixtures (`conftest.py`):
   - `headless_game` fixture: creates `Game(headless=True)`
   - `playing_state` fixture: creates PlayingState via `from_snapshot()` with default positions
   - `seeded_rng` fixture: `random.Random(42)` for deterministic tests
3. Test: headless mode works
   - `Game(headless=True)` creates without error
   - `game.tick()` advances state without display/mixer calls
4. Test: `from_snapshot()` creates valid state
   - Construct PlayingState with preset positions, score, level
   - Verify all entities are at expected positions
   - Verify score and level match
5. Test: ghost chase targeting
   - **Blinky**: place Pac-Man at (10, 15), verify Blinky targets (10, 15)
   - **Pinky**: place Pac-Man at (10, 15) facing RIGHT, verify target (14, 15)
   - **Pinky UP bug**: Pac-Man facing UP at (10, 15), verify target (6, 11) — 4 up AND 4 left
   - **Inky**: place Pac-Man at (10, 15), Blinky at (8, 15), verify correct doubled vector
   - **Clyde far**: Clyde at (1, 1), Pac-Man at (20, 20) — targets Pac-Man (>8 tiles)
   - **Clyde near**: Clyde at (10, 15), Pac-Man at (12, 15) — targets scatter corner (<8 tiles)
6. Test: pellet eating increments score
   - Create playing state, tick Pac-Man into pellet tile
   - Verify score increased by 10
7. Test: seeded RNG determinism
   - Create two Random(42) instances
   - Run frightened direction choices
   - Verify identical sequences
8. Test: ghost chain scoring
   - Set up frightened ghosts, eat them in sequence
   - Verify 200, 400, 800, 1600 point awards

## Files
- `tests/__init__.py` — empty
- `tests/conftest.py` — shared fixtures (~30-50 lines)
- `tests/test_ghost_targeting.py` — ghost AI tests (~80-120 lines)
- `tests/test_gameplay.py` — gameplay mechanic tests (~60-100 lines)

## Acceptance Criteria
- [ ] All tests pass with `pytest tests/`
- [ ] Tests run without display (headless)
- [ ] Ghost targeting tests verify all 4 ghosts including UP overflow bugs
- [ ] Seeded RNG produces deterministic results
- [ ] Score tests verify pellet and ghost chain scoring
- [ ] `from_snapshot()` tests verify injectable state works

## Learnings
None yet.

## Notes
- Tests should import from the game modules directly, not through main.py
- Use pytest (standard, no special test runner needed)
- The from_snapshot() classmethod was created in task 5-playing-core
- Ghost targeting tests can be unit tests (just call chase_target() with mock positions)
- Keep tests focused — don't try to test everything, just key regression scenarios
