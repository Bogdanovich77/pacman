# Pac-Man Game Design Document (Pygame)

## Overview

A faithful recreation of the classic 1980 Namco Pac-Man arcade game built with Python and pygame-ce (Community Edition). The game features authentic ghost AI, grid-based movement with input buffering, a tile-based maze system, and progressive difficulty across levels.

## Tech Stack

- **Language**: Python 3.12+
- **Framework**: pygame-ce (Community Edition) — actively maintained fork of pygame with performance improvements
- **Installation**: `pip install pygame-ce` (imports as `import pygame`)

## Constraints & Requirements

- Faithful reproduction of original arcade mechanics (ghost AI, speed tables, mode timing)
- 60 FPS fixed timestep game loop
- Keyboard input with direction buffering (pre-turn system)
- Scalable display using `pygame.SCALED` flag
- All assets loaded at startup; no per-frame allocations
- Sound via pygame.mixer with dedicated channels per sound role

---

## 1. Project Structure

```
pacman/
├── main.py                  # Entry point: init pygame, create Game, run()
├── settings.py              # All constants: TILE_SIZE, FPS, colors, timing tables
├── core/
│   ├── __init__.py
│   ├── game.py              # Game class: main loop, clock, display, state manager
│   ├── state_manager.py     # StateManager + GameState base class
│   └── assets.py            # Asset loader: images, sounds, fonts (singleton cache)
├── states/
│   ├── __init__.py
│   ├── title.py             # TitleState
│   ├── playing.py           # PlayingState - orchestrates all gameplay
│   ├── paused.py            # PausedState (push-down overlay)
│   └── game_over.py         # GameOverState
├── entities/
│   ├── __init__.py
│   ├── pacman.py            # PacMan class (movement, animation, input buffer)
│   ├── ghost.py             # Ghost base class + GhostMode enum
│   ├── blinky.py            # Blinky (Red) - direct chase
│   ├── pinky.py             # Pinky (Pink) - ambush (4 tiles ahead)
│   ├── inky.py              # Inky (Cyan) - uses Blinky+Pacman vector
│   ├── clyde.py             # Clyde (Orange) - conditional chase/scatter
│   ├── pellet.py            # Pellet, PowerPellet
│   └── fruit.py             # Fruit (bonus item with timer)
├── world/
│   ├── __init__.py
│   ├── maze.py              # Maze class: loads layout, tile queries, can_move()
│   ├── maze_layout.txt      # ASCII maze definition (28x31)
│   └── pathfinding.py       # Ghost target-tile distance calculations
├── ui/
│   ├── __init__.py
│   ├── hud.py               # Score, lives display, level indicator
│   └── animator.py          # Animator class for sprite frame cycling
└── assets/
    ├── images/
    │   └── sprites.png      # Single spritesheet (16x16 base tiles)
    ├── sounds/
    │   ├── intro.wav
    │   ├── munch_a.wav
    │   ├── munch_b.wav
    │   ├── siren.wav
    │   ├── power_siren.wav
    │   ├── ghost_eaten.wav
    │   ├── death.wav
    │   └── extra_life.wav
    └── fonts/
        └── PressStart2P.ttf
```

---

## 2. Game Loop & Timing

### Fixed Timestep

```python
FIXED_DT = 1.0 / 60.0  # 60 logic updates per second
```

The game uses a fixed timestep accumulator pattern. Ghost AI timers (scatter/chase cycle: 7s, 20s, etc.) must be deterministic — variable dt accumulated over frames would drift.

<!-- ADDED BY /research — accumulator cap to prevent spiral of death -->
**Accumulator cap**: Clamp the accumulator to a maximum of `MAX_FRAME_TIME = 0.25` seconds (15 ticks). If the game falls behind (OS suspend, window drag, etc.), excess time is dropped rather than caught up. This prevents burst-processing dozens of update() calls in one frame, which would corrupt ghost AI timers and mode schedules. The game effectively enters slow-motion rather than fast-forwarding.

```python
clock = pygame.time.Clock()
accumulator = 0.0
MAX_FRAME_TIME = 0.25  # Cap at 250ms to prevent spiral of death

while running:
    real_dt = clock.tick(120) / 1000.0
    accumulator += min(real_dt, MAX_FRAME_TIME)
    handle_events()
    while accumulator >= FIXED_DT:
        update(FIXED_DT)
        accumulator -= FIXED_DT
    render()
    pygame.display.flip()
```

<!-- ADDED BY /research — display scaling clarification -->
### Display Scaling

Use nearest-neighbor scaling (the default for `pygame.SCALED`) to preserve pixel-authentic rendering. The logical resolution is the only resolution the game renders to — `pygame.SCALED` handles upscaling to the OS window automatically. The `vsync=1` parameter is a hint; if the platform ignores it, the `clock.tick(120)` cap still limits the polling rate and the fixed-DT accumulator ensures game logic runs at exactly 60 Hz regardless of actual frame rate.

### Display Setup

```python
LOGICAL_WIDTH  = 448   # 28 tiles * 16px
LOGICAL_HEIGHT = 576   # 36 tiles * 16px (31 playfield + 5 HUD)
TILE_SIZE      = 16

screen = pygame.display.set_mode(
    (LOGICAL_WIDTH, LOGICAL_HEIGHT),
    pygame.SCALED | pygame.RESIZABLE,
    vsync=1
)
```

---

## 3. State Management

### Dictionary-Based State Machine

```python
class GameState:
    def __init__(self):
        self.done = False
        self.next_state = None
        self.persist = {}  # data passed between states (score, lives, level)

    def startup(self, persistent): ...
    def get_event(self, event): ...
    def update(self, dt): ...
    def draw(self, surface): ...
```

States: `title`, `playing`, `paused` (push-down overlay), `game_over`

<!-- ADDED BY /research — push-down stack semantics -->
### Push-Down Stack Semantics

The StateManager maintains both a state dictionary (for lookups) and an explicit stack. When `paused` is pushed, `PlayingState` remains on the stack beneath it.

- **draw()**: Called on all stacked states bottom-to-top (PlayingState draws the board, then PausedState draws its overlay on top)
- **update()**: Called on the **top state only** (PlayingState does NOT receive update() while paused — all game timers freeze)
- **get_event()**: Routed to the **top state only** (PausedState handles unpause input; PlayingState does not process keys)

### In-Play Sub-States

<!-- ADDED BY /research — gameplay micro-states within PlayingState -->
PlayingState internally manages several sub-states via a `play_phase` enum rather than separate GameState classes. All gameplay timers (scatter/chase, frightened, fruit) **pause** during these sub-states unless noted:

| Sub-State | Duration | Description |
|-----------|----------|-------------|
| `READY` | ~2s (120 frames) after intro, ~1s (60 frames) after life loss | "READY!" text displayed. All entities frozen. Plays at level start and after each death. |
| `PLAYING` | — | Normal gameplay. All systems active. |
| `GHOST_EATEN` | ~1s (60 frames) | Brief freeze when ghost is eaten. Score popup displayed at ghost position. Pac-Man invisible, other ghosts frozen. The eaten ghost's eyes begin returning to house when this ends. |
| `DEATH` | ~1.5s freeze + ~1.7s animation | On ghost collision: all entities freeze for ~1s. Ghosts disappear. Death animation plays (10 frames at 6 fps ≈ 1.67s). Pellet state is **preserved** (dots already eaten remain eaten). |
| `LEVEL_CLEAR` | ~2s flash + ~1s pause | All 244 pellets eaten. Maze flashes white/blue ~4 times. Ghosts disappear. After animation, next level loads with all state reset. |

---

## 4. Maze System

### Map Representation

ASCII text file parsed at load time. 28 columns x 31 rows.

```
# maze_layout.txt — Key: # wall, . pellet, @ power pellet, - ghost door, space empty
############################
#............##............#
#.####.#####.##.#####.####.#
#@#  #.#   #.##.#   #.#  #@#
...
```

### Tile Types

| Char | Constant | Value |
|------|----------|-------|
| `#`  | WALL | 1 |
| `.`  | PELLET | 2 |
| `@`  | POWER_PELLET | 3 |
| `-`  | GHOST_DOOR | 4 |
| ` `  | EMPTY | 0 |
| `T`  | TUNNEL | 5 |

### Collision Detection

Tile-coordinate lookup — convert pixel position to tile index and check the map array:

```python
def can_move(maze, tile_col, tile_row):
    if out_of_bounds(tile_col, tile_row):
        return False
    return maze[tile_row][tile_col] not in (WALL, GHOST_DOOR)
```

### Tunnel Wrap-Around

Row 14 of the playfield. When an entity exits the left/right edge, position wraps to the opposite side. Ghosts slow to ~40% speed in the tunnel; Pac-Man is unaffected.

<!-- ADDED BY /research — tunnel boundary specification -->
**Tunnel boundaries**: The tunnel speed penalty zone for ghosts applies to tiles marked as `TUNNEL` (type 5) in the maze layout. Wrap-around occurs when an entity's pixel position moves past column 0 (left edge) or column 27 (right edge) — the position is set to the opposite edge. The `can_move()` function handles tunnel tiles by allowing movement through them; the out-of-bounds check is bypassed specifically for the tunnel row. An entity mid-wrap (at the edge boundary) is considered to be at a valid tile position for collision purposes.

### Rendering

Pre-render the maze walls to a single Surface at level load (the "background surface"). This surface contains **only walls** — it is static and never modified during gameplay.

<!-- ADDED BY /research — pellet rendering clarification -->
**Pellets** are rendered as individual sprites on top of the background each frame, controlled by a pellet grid (boolean array tracking which pellets remain). When a pellet is eaten, its grid entry is set to False and it stops being drawn. This avoids mutating the background surface and integrates cleanly with dirty-rect optimization — the pellet sprite is simply removed from the render list.

**Power pellets** flash by toggling their `visible` flag every ~10 frames (~6 Hz blink rate). When invisible, they are excluded from the render pass. Power pellets use `DirtySprite` with `dirty = 1` on each visibility toggle so the background is restored correctly underneath.

---

## 5. Pac-Man Movement

### Grid-Based with Input Buffering

Pac-Man moves pixel-by-pixel but can only change direction when aligned to a tile center.

<!-- ADDED BY /research — sub-pixel movement system -->
### Sub-Pixel Speed Accumulator

Speed percentages from the tables below produce fractional pixels-per-frame values (e.g., 80% of 75.76 px/sec at 60fps ≈ 1.01 px/frame). Each entity maintains a **float position accumulator**. Each tick, the speed value is added to the accumulator. The entity moves by `int(accumulator)` pixels, and the remainder is preserved for the next tick. This ensures smooth, accurate movement without requiring speeds to divide evenly into TILE_SIZE.

The constraint that matters is: **direction changes only occur when the entity's pixel position is aligned to a tile center** (i.e., `pixel_pos % TILE_SIZE == 0`). The sub-pixel accumulator naturally handles this — the entity arrives at tile centers through accumulation, and the turn check happens at that moment.

<!-- ADDED BY /research — input buffer duration specified -->
**Input buffer**: The most recently pressed direction is stored in `queued_dir`. Each frame, the game attempts to apply it. If the target tile is open, the turn commits. If blocked, the buffer persists for **8 frames** (~133ms) before expiring. This is a flat frame count measured from when the key was pressed — it does not vary based on distance to tile center.

**180-degree reversal** is always allowed immediately, even mid-tile.

### Speed Per Level

| Level(s) | Pac-Man Normal | Pac-Man (Eating) |
|----------|---------------|-----------------|
| 1        | 80%           | 71%             |
| 2-4      | 90%           | 79%             |
| 5-20     | 100%          | 87%             |
| 21+      | 90%           | 79%             |

Base speed: ~75.76 pixels/second. Eating a pellet pauses Pac-Man for 1 frame; eating a power pellet pauses for 3 frames.

---

## 6. Ghost AI

### Ghost Personalities

Each ghost has a unique chase targeting algorithm:

| Ghost | Name | Chase Target | Scatter Corner |
|-------|------|-------------|----------------|
| Blinky | Shadow (Red) | Pac-Man's current tile | Top-right |
| Pinky | Speedy (Pink) | 4 tiles ahead of Pac-Man (UP bug: 4 up + 4 left) | Top-left |
| Inky | Bashful (Cyan) | Vector from Blinky through 2-tiles-ahead-of-Pac-Man, doubled | Bottom-right |
| Clyde | Pokey (Orange) | Pac-Man if >8 tiles away; own scatter corner if closer | Bottom-left |

### Ghost Modes (State Machine)

```python
class GhostMode(Enum):
    SCATTER    = auto()  # Target home corner
    CHASE      = auto()  # Unique targeting per ghost
    FRIGHTENED = auto()  # Random movement, blue color
    EATEN      = auto()  # Eyes returning to ghost house
    HOUSE      = auto()  # Inside ghost house, bouncing
```

### Mode Timing Schedule

| Phase | Level 1 | Levels 2-4 | Levels 5+ |
|-------|---------|-----------|-----------|
| Scatter 1 | 7s | 7s | 5s |
| Chase 1 | 20s | 20s | 20s |
| Scatter 2 | 7s | 7s | 5s |
| Chase 2 | 20s | 20s | 20s |
| Scatter 3 | 5s | 5s | 5s |
| Chase 3 | 20s | 1,033s | 1,037s |
| Scatter 4 | 5s | 1/60s | 1/60s |
| Chase 4+ | Permanent | Permanent | Permanent |

The scatter/chase timer **pauses** during frightened mode and resumes when it ends.

### Movement Rules

1. **One-tile lookahead**: At each tile entry, choose the adjacent direction that minimizes Euclidean distance to target tile
2. **No reversal** except on mode transitions (scatter↔chase, entering frightened)
3. **Tie-breaking priority**: Up > Left > Down > Right
4. **No-upward zones**: Two intersections above the ghost house forbid upward turns
5. **Frightened mode**: Random direction at intersections (no target tile)

### Ghost Speed Table

| Level(s) | Normal | Tunnel | Frightened | Eaten (eyes) |
|----------|--------|--------|------------|-------------|
| 1        | 75%    | 40%    | 50%        | ~150%       |
| 2-4      | 85%    | 45%    | 55%        | ~150%       |
| 5-20     | 95%    | 50%    | 60%        | ~150%       |
| 21+      | 95%    | 50%    | N/A        | ~150%       |

### Cruise Elroy (Blinky Acceleration)

When remaining dots drop below a threshold, Blinky speeds up and ignores scatter mode:

| Level | Elroy 1 Trigger | Elroy 1 Speed | Elroy 2 Trigger | Elroy 2 Speed |
|-------|-----------------|---------------|-----------------|---------------|
| 1     | 20 dots left    | 80%           | 10 dots left    | 85%           |
| 2     | 30 dots left    | 90%           | 15 dots left    | 95%           |
| 3-4   | 40 dots left    | 90%           | 20 dots left    | 95%           |
| 5+    | 40+ dots left   | 100%          | 20+ dots left   | 105%          |

Elroy is suspended after a life loss until Clyde exits the ghost house.

### Ghost House Release

**Personal dot counters** (normal play): Pinky exits immediately; Inky at 30 dots (level 1); Clyde at 60 dots (level 1). By level 3+, all exit immediately.

**Global counter** (after life loss): Pinky at 7 dots, Inky at 17, Clyde at 32.

<!-- ADDED BY /research — counter transition rules -->
**Counter transition rules**:
- On life loss, the system switches from personal counters to the global counter. Personal counters are **preserved** but inactive.
- The global counter increments each time Pac-Man eats a dot (not power pellet).
- When Clyde's global threshold (32) is reached and Clyde exits, the system reverts to **personal counters** for any future ghosts still in the house (though typically all are released by this point).
- If a second life is lost while the global counter is active, the global counter **resets to zero** and restarts.
- Blinky is always outside the house and never uses either counter system. The release order is always: Pinky → Inky → Clyde.

**Backup timer**: If no dots eaten for 4 seconds (levels 1-4) or 3 seconds (5+), force-release next ghost.

<!-- ADDED BY /research — frightened mode re-activation behavior -->
### Frightened Mode Re-Activation

When a power pellet is eaten while ghosts are already in FRIGHTENED mode:
- The frightened timer **resets to full duration** for all currently frightened ghosts
- All frightened ghosts **reverse direction** immediately (same as initial frightened entry)
- The ghost chain score multiplier **resets to 200** (chain is per power pellet, not cumulative)
- Ghosts that are in EATEN mode (returning eyes) are **unaffected** — they do not become frightened again

### Frightened Mode Duration

| Level | Duration | Flashes |
|-------|----------|---------|
| 1     | 6s       | 5       |
| 2     | 5s       | 5       |
| 3     | 4s       | 5       |
| 4     | 3s       | 5       |
| 5     | 2s       | 5       |
| 6     | 5s       | 5       |
| 7-8   | 2s       | 5       |
| 9     | 1s       | 3       |
| 10    | 5s       | 5       |
| 11    | 2s       | 5       |
| 12-13 | 1s       | 3       |
| 14    | 3s       | 5       |
| 15-16 | 1s       | 3       |
| 17    | 0s       | 0       |
| 18    | 1s       | 3       |
| 19+   | 0s       | 0       |

<!-- ADDED BY /research — level transition state reset -->
### Level Transition Reset

When all 244 pellets are eaten and the next level begins:
- Scatter/chase mode timer restarts from **Phase 1** (Scatter 1) using the new level's timing table
- All ghosts return to their starting positions (Blinky outside, others in house)
- Cruise Elroy state is **cleared** (resets based on new level's dot count)
- Ghost dot counters reset to the **new level's thresholds**
- Ghost mode set to SCATTER for all active ghosts
- The global counter (life-loss counter) is **not active** after a level transition — personal counters are used
- Pac-Man returns to starting position facing left

### Collision Detection

<!-- ADDED BY /research — collision timing and ordering -->
Collision between Pac-Man and ghosts is evaluated **once per logical tick**, after all entity positions have been updated for that tick. The check is **tile-based**: if Pac-Man and a ghost occupy the same tile after movement, a collision is registered.

**Update order within a tick**: Pac-Man moves first, then ghosts move in order (Blinky → Pinky → Inky → Clyde). After all moves, collision is checked. This means a ghost and Pac-Man cannot "pass through" each other in a single tick because the collision check happens at the end of the tick, catching any overlap.

For the edge case where entities move fast enough to skip tiles (only possible with eaten-ghost eyes at ~150% speed), collision is still checked at the final position only — not along the path. This matches the original arcade behavior.

---

## 7. Scoring

| Item | Points |
|------|--------|
| Pellet | 10 |
| Power Pellet | 50 |
| Ghost chain | 200 → 400 → 800 → 1,600 |
| Cherry (L1) | 100 |
| Strawberry (L2) | 300 |
| Orange (L3-4) | 500 |
| Apple (L5-6) | 700 |
| Melon (L7-8) | 1,000 |
| Galaxian (L9-10) | 2,000 |
| Bell (L11-12) | 3,000 |
| Key (L13+) | 5,000 |

<!-- ADDED BY /research — extra life policy -->
**Extra life** at 10,000 points — **one only**, no further lives awarded at higher scores. This matches the original arcade's default DIP switch setting. There is no maximum life cap (the player starts with 3 lives and can accumulate more through the single 10k bonus, but there is no mechanism to gain additional lives beyond that). Ghost chain resets per power pellet.

### Fruit Timing

First fruit at 70 pellets eaten, second at 170. Disappears after ~9-10 seconds if not eaten.

---

## 8. Animation

### Pac-Man Mouth Cycle

4-frame looping animation: closed → slightly open → fully open → slightly open. Direction-specific sprites (pre-rotated on spritesheet).

<!-- ADDED BY /research — death animation timing -->
**Death animation**: Non-looping 10-frame sequence at 6 fps (~1.67s total). On the frame of ghost collision, Pac-Man's walk animation stops immediately — no additional walk frames. The death animation always starts from the same frame (an upward-opening "deflation" effect) regardless of which direction Pac-Man was facing at the time of death.

### Animator Class

Stores spritesheet coordinate pairs and cycles at configurable speed. Supports `loop` flag (False for death animation) and `finished` detection.

### Ghost Sprites

Each ghost has directional sprites (up/down/left/right) on separate spritesheet rows, plus frightened (blue body), flashing (white alternating), and eaten (eyes-only) variants.

---

## 9. Sound Design

### Mixer Setup

```python
pygame.mixer.pre_init(frequency=44100, size=-16, channels=2, buffer=512)
pygame.mixer.set_num_channels(8)
```

### Sound Channels

| Channel | Role |
|---------|------|
| 0 | Intro music |
| 1 | Munch (waka-waka) |
| 2 | Siren (looped background) / power siren |
| 3 | Ghost eaten |
| 4 | Death |
| 5 | Extra life / fruit |

<!-- ADDED BY /research — sound transition rules -->
**Munch alternation**: One munch sound per pellet eaten, alternating between munch_a and munch_b. A boolean flag tracks which to play next.

**Siren transitions**: When entering FRIGHTENED mode, Channel 2 is stopped and power_siren starts immediately (no fade). When frightened ends, power_siren stops and the siren resumes. Siren pitch/speed increases as fewer pellets remain (reflected by selecting from different siren sound variants if available, or adjusting playback). The transition is a hard cut — no crossfade.

---

## 10. Pygame-ce Best Practices

### Performance Rules

1. **`convert()` / `convert_alpha()` every surface at load time** — ~5-6x blit speedup
2. **Never create Surface objects in the game loop** — font.render(), transform.scale(), etc. at startup only
3. **Clear event queue every frame** — `pygame.event.get()` prevents OS "not responding"
4. **Pre-render maze to background Surface** — blit once per level load
5. **Use `pygame.sprite.LayeredDirty`** for automatic dirty-rect optimization
6. **Use `fblits()`** (pygame-ce) for batch pellet rendering

### Color Palette

```python
BLACK        = (0, 0, 0)
MAZE_BLUE    = (33, 33, 255)
PAC_YELLOW   = (255, 255, 0)
BLINKY_RED   = (255, 0, 0)
PINKY_PINK   = (255, 184, 255)
INKY_CYAN    = (0, 255, 255)
CLYDE_ORANGE = (255, 184, 82)
GHOST_SCARED = (33, 33, 255)
PELLET_COLOR = (255, 184, 174)
```

### Spritesheet System

Single spritesheet loaded once. Frames extracted via `subsurface()` (zero-copy). 16x16 base tile size. Pre-rotated directional sprites (no runtime rotation).

---

## 11. Authenticity Checklist

- [ ] Pinky's UP overflow bug (target is 4 up AND 4 left when Pac-Man faces up)
- [ ] Inky's UP overflow bug (intermediate is 2 up AND 2 left)
- [ ] No reversal on frightened-mode exit (only on entry)
- [ ] Mode timer pauses during frightened mode
- [ ] Upward movement restriction at two specific tiles above ghost house
- [ ] Tunnel speed penalty for ghosts only
- [ ] Cruise Elroy suspension on life loss (until Clyde exits house)
- [ ] Ghost chain scoring (200/400/800/1600) resets per power pellet
- [ ] Scatter corners are outside the playfield (causes corner-looping behavior)
- [ ] Tie-breaking: Up > Left > Down > Right
- [ ] Ghost eyes return to house at high speed after being eaten
- [ ] Power pellets flash by toggling visibility
- [ ] Fruit appears at 70 and 170 pellets eaten, disappears after 9-10 seconds

---

## Resolved Decisions

1. **Art style**: **Programmatic shapes** — generate sprites with `pygame.draw` (circles, rectangles). No external art assets needed for v1.
2. **Multiple levels**: **Full 21-level difficulty progression** — all speed tables, frightened durations, fruit types, and Cruise Elroy thresholds from the original arcade.
3. **High scores**: **Local JSON file** — persist top 10 scores to a JSON file. Requires a high score entry/display screen.
4. **Level 256 kill screen**: **Handle gracefully** — levels beyond 255 continue using level 21+ difficulty settings. No artificial cap or corruption.
5. **Testability**: **Full test harness** — headless mode (run game loop without display), injectable game state (construct PlayingState with preset positions/scores/maze state), seeded RNG for frightened-mode direction selection, and ability to drive the game loop programmatically for automated regression testing of ghost AI and scoring.

### High Score System

Persist top 10 scores to `~/.pacman/highscores.json`. Format:

```json
[
  {"name": "AAA", "score": 999990, "level": 255},
  {"name": "BBB", "score": 50000, "level": 12}
]
```

The high score entry screen allows 3-character initials (uppercase A-Z) entered with up/down arrows per character, matching the arcade convention. Display the high score table on the title screen and after game over.

### Testability Architecture

- **Headless mode**: `Game(headless=True)` skips `pygame.display` and `pygame.mixer` initialization. The game loop runs update() without render() or event polling.
- **Injectable state**: `PlayingState.from_snapshot(maze_state, entities, score, level)` constructs a mid-game state from a dictionary for unit tests.
- **Seeded RNG**: Frightened-mode random direction uses a dedicated `random.Random(seed)` instance, not the global random module. Tests pass a fixed seed.
- **Tick-driven loop**: `game.tick()` advances one fixed-DT step and returns the game state, allowing tests to step frame-by-frame and assert on intermediate states.
