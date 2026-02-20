# Pac-Man (Pygame)

## Overview
Faithful recreation of the classic 1980 Namco Pac-Man arcade game built with Python and pygame-ce. Features authentic ghost AI, grid-based movement with input buffering, tile-based maze, and full 21-level difficulty progression.

## Tech Stack
- **Language**: Python 3.12+
- **Framework**: pygame-ce (Community Edition) — `pip install pygame-ce`, imports as `import pygame`
- **No external art assets**: v1 uses programmatic shapes via `pygame.draw`
- **High scores**: Local JSON at `~/.pacman/highscores.json`

## Architecture

### File Structure
```
pacman/
├── main.py                  # Entry point: init pygame, create Game, run()
├── settings.py              # Constants: TILE_SIZE, FPS, colors, timing tables
├── core/
│   ├── game.py              # Game class: main loop, clock, display, state manager
│   ├── state_manager.py     # StateManager + GameState base class (push-down stack)
│   └── assets.py            # Asset loader: images, sounds, fonts (singleton cache)
├── states/
│   ├── title.py             # TitleState (shows high scores)
│   ├── playing.py           # PlayingState — orchestrates gameplay, manages play_phase sub-states
│   ├── paused.py            # PausedState (push-down overlay)
│   └── game_over.py         # GameOverState (high score entry)
├── entities/
│   ├── pacman.py            # PacMan: movement, animation, input buffer (8-frame expiry)
│   ├── ghost.py             # Ghost base class + GhostMode enum
│   ├── ghost_house.py       # GhostHouse: release manager (dot counters, global counter, backup timer)
│   ├── mode_timer.py        # ModeTimer: scatter/chase schedule, frightened timing, ghost-chain scoring
│   ├── blinky.py            # Red — direct chase, Cruise Elroy acceleration
│   ├── pinky.py             # Pink — 4 tiles ahead (UP overflow bug)
│   ├── inky.py              # Cyan — Blinky+Pacman vector doubled
│   ├── clyde.py             # Orange — chase if >8 tiles, else scatter
│   ├── pellet.py            # Pellet, PowerPellet (flashing visibility toggle)
│   └── fruit.py             # Bonus fruit with timer (~9-10s)
├── world/
│   ├── maze.py              # Maze: loads ASCII layout, tile queries, can_move()
│   ├── maze_layout.txt      # 28x31 ASCII maze definition
│   └── pathfinding.py       # Ghost target-tile Euclidean distance calculations
├── ui/
│   ├── hud.py               # Score, lives, level indicator
│   ├── animator.py          # Sprite frame cycling (loop flag, finished detection)
│   └── high_scores.py       # High score JSON persistence (~/.pacman/highscores.json)
├── tests/
│   ├── conftest.py          # Shared fixtures: headless_game, playing_state, seeded_rng
│   ├── test_ghost_targeting.py  # Ghost chase_target() unit tests (all 4 ghosts)
│   └── test_gameplay.py     # Headless mode, from_snapshot, pellet/score, RNG, chain scoring
└── assets/                  # Sound files (.wav), fonts (.ttf)
```

### Key Patterns
- **Fixed timestep**: 60Hz update loop with accumulator (capped at 250ms to prevent spiral of death)
- **State machine**: Dictionary-based with push-down stack (draw all stacked states, update/events top only)
- **Play phases**: `READY`, `PLAYING`, `GHOST_EATEN`, `DEATH`, `LEVEL_CLEAR` as enum within PlayingState
- **Sub-pixel movement**: Float position accumulator; direction changes only at tile-center alignment
- **Tile-based collision**: Convert pixel → tile index; check after all entities move each tick
- **Update order**: Pac-Man → Blinky → Pinky → Inky → Clyde → collision check
- **Headless mode**: `Game(headless=True)` for testing without display/mixer
- **Tick-driven**: `game.tick()` advances one fixed-DT step, returns state for testing

## Display
- Logical: 448x576 (28x16 tiles wide, 36x16 tiles tall — 31 playfield + 5 HUD)
- `pygame.SCALED | pygame.RESIZABLE` with nearest-neighbor upscaling
- Pre-rendered maze wall surface (static); pellets drawn per-frame from boolean grid

## Maze
- ASCII format: `#` wall, `.` pellet, `@` power pellet, `-` ghost door, ` ` empty, `T` tunnel
- 28 columns x 31 rows; 244 total pellets (including 4 power pellets)
- Tunnel on row 14 — ghosts slow to ~40% speed; Pac-Man unaffected

## Ghost AI
- **Targeting**: One-tile lookahead, minimize Euclidean distance to target
- **Tie-breaking**: Up > Left > Down > Right
- **No reversal** except on scatter↔chase transition and frightened entry
- **No-upward zones**: Two tiles above ghost house
- **Scatter/chase timer pauses** during frightened mode
- **Cruise Elroy**: Blinky accelerates when few dots remain; suspended on life loss until Clyde exits
- **Ghost house release**: Personal dot counters (normal) / global counter (after life loss) / backup timer (3-4s)

## Scoring
- Pellet: 10, Power Pellet: 50, Ghost chain: 200→400→800→1600 (resets per power pellet)
- Fruit: Cherry(100) → Strawberry(300) → Orange(500) → Apple(700) → Melon(1000) → Galaxian(2000) → Bell(3000) → Key(5000)
- Extra life at 10,000 points (one only)
- Fruit appears at 70 and 170 pellets eaten

## Conventions
- All constants in `settings.py` — no magic numbers in game code
- `convert()` / `convert_alpha()` every surface at load time
- Never create Surface objects in the game loop
- Pre-render static assets at startup
- Dedicated `random.Random(seed)` for frightened mode (not global random)
- Sound channels: 0=intro, 1=munch, 2=siren, 3=ghost_eaten, 4=death, 5=extra_life
- Tests: `python -m pytest tests/ -v` — all tests headless, use `PlayingState.from_snapshot()`

## Do NOT
- Use variable dt for game logic — always use FIXED_DT
- Create surfaces or call font.render() during the game loop
- Use global random — use seeded RNG instance for testability
- Skip `convert()` on loaded surfaces
- Allow ghosts to reverse direction except on mode transitions

## Development
- **Setup**: `python3 -m venv venv && source venv/bin/activate && pip install pygame-ce pytest`
- **Run**: `python main.py`
- **Test**: `python -m pytest tests/ -v` (44 tests, all headless, ~0.1s)

## CLAUDE.md Maintenance
Update this file when: new modules/directories created, shared types added, dependencies changed, conventions established, files moved/renamed/removed. Don't update for internal bug fixes or test-only changes. Keep it scannable — one line per item, move detail to `/docs/`.
