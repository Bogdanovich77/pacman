"""PlayingState -- core gameplay state.

Orchestrates the maze, Pac-Man, ghosts, pellets, fruit, scoring, and play-phase
sub-states (READY, PLAYING, GHOST_EATEN, DEATH, LEVEL_CLEAR).
"""

from __future__ import annotations

import random
from enum import Enum, auto

import pygame

from core.state_manager import GameState
from entities.blinky import Blinky
from entities.clyde import Clyde
from entities.fruit import Fruit
from entities.ghost import Ghost, GhostMode
from entities.ghost_house import GhostHouse
from entities.inky import Inky
from entities.mode_timer import ModeTimer
from entities.pacman import PacMan
from entities.pellet import PowerPellet
from entities.pinky import Pinky
from settings import (
    BLACK,
    COLS,
    DEATH_ANIMATION_FRAMES,
    DEATH_FREEZE_FRAMES,
    DEATH_POST_FRAMES,
    EXTRA_LIFE_SCORE,
    FIXED_DT,
    FRUIT_APPEAR_PELLETS,
    GHOST_EATEN_FREEZE_FRAMES,
    LEVEL_CLEAR_FLASH_FRAMES,
    LEVEL_CLEAR_FLASH_INTERVAL,
    LEVEL_CLEAR_FREEZE_FRAMES,
    LEVEL_CLEAR_PAUSE_FRAMES,
    LOGICAL_HEIGHT,
    LOGICAL_WIDTH,
    PELLET,
    PELLET_PAUSE_FRAMES,
    PELLET_SCORE,
    POWER_PELLET,
    POWER_PELLET_PAUSE_FRAMES,
    POWER_PELLET_SCORE,
    READY_DURATION_DEATH,
    READY_DURATION_START,
    ROWS,
    TILE_SIZE,
    WHITE,
    Direction,
    get_fruit,
)
from ui.hud import HUD
from world.maze import Maze


# Fruit spawn tile (below ghost house)
_FRUIT_COL = 14
_FRUIT_ROW = 17


class PlayPhase(Enum):
    """Sub-states within PlayingState."""

    READY = auto()
    PLAYING = auto()
    GHOST_EATEN = auto()
    DEATH = auto()
    LEVEL_CLEAR = auto()


class PlayingState(GameState):
    """Core gameplay state: maze, Pac-Man, ghosts, pellets, fruit, scoring."""

    def __init__(self) -> None:
        super().__init__()

        # These are set in startup(); declared here for clarity.
        self.maze: Maze | None = None
        self.pacman: PacMan | None = None
        self.hud: HUD | None = None
        self.power_pellets: list[PowerPellet] = []
        self.fruit: Fruit | None = None

        # Ghost instances
        self.blinky: Blinky | None = None
        self.pinky: Pinky | None = None
        self.inky: Inky | None = None
        self.clyde: Clyde | None = None
        self.ghosts: list[Ghost] = []

        # Ghost subsystems
        self.mode_timer: ModeTimer | None = None
        self.ghost_house: GhostHouse | None = None
        self.rng: random.Random = random.Random(42)

        self.play_phase: PlayPhase = PlayPhase.READY
        self.ready_timer: int = 0

        self.score: int = 0
        self.high_score: int = 0
        self.lives: int = 3
        self.level: int = 1
        self.pellets_eaten: int = 0
        self.extra_life_awarded: bool = False

        # Track which pellet-count thresholds have triggered fruit spawns
        self._fruit_spawned_at: set[int] = set()

        # Pre-rendered "READY!" text
        self._ready_surface: pygame.Surface | None = None

        # Whether this is the very first start of a level (affects ready duration)
        self._is_level_start: bool = True

        # Headless flag (propagated to Maze)
        self._headless: bool = False

        # Ghost-eaten phase state
        self._ghost_eaten_timer: int = 0
        self._ghost_eaten_score: int = 0
        self._ghost_eaten_pos: tuple[int, int] = (0, 0)

        # Set of ghosts currently in EATEN mode (eyes heading to house).
        # Used to detect the EATEN -> HOUSE transition for accept_returning_ghost.
        self._eaten_ghosts: set[Ghost] = set()

        # Death pending flag (for task #14 -- normal ghost collision)
        self._death_pending: bool = False

        # DEATH phase state
        self._death_phase: int = 0      # 0=freeze, 1=animation, 2=post-death
        self._death_timer: int = 0      # Countdown timer for current death sub-phase
        self._death_anim_frame: int = 0  # Current frame of the death animation

        # LEVEL_CLEAR phase state
        self._level_clear_phase: int = 0     # 0=freeze, 1=flash, 2=pause
        self._level_clear_timer: int = 0     # Countdown for current sub-phase
        self._level_clear_white: bool = False  # True when showing white walls

    # ------------------------------------------------------------------
    # Lifecycle
    # ------------------------------------------------------------------

    def startup(self, persistent: dict) -> None:
        """Initialise (or re-initialise) gameplay from *persistent* data."""
        super().startup(persistent)

        self.score = persistent.get("score", 0)
        self.lives = persistent.get("lives", 3)
        self.level = persistent.get("level", 1)
        self.high_score = persistent.get("high_score", 0)
        self.extra_life_awarded = persistent.get("extra_life_awarded", False)
        self._headless = persistent.get("headless", False)
        self._is_level_start = persistent.get("is_level_start", True)

        # Create maze
        self.maze = Maze(headless=self._headless)

        # Create Pac-Man
        self.pacman = PacMan()
        self.pacman.set_level(self.level)

        # Create ghosts (update order: Blinky -> Pinky -> Inky -> Clyde)
        self.blinky = Blinky()
        self.pinky = Pinky()
        self.inky = Inky()
        self.clyde = Clyde()
        self.ghosts = [self.blinky, self.pinky, self.inky, self.clyde]
        for ghost in self.ghosts:
            ghost.level = self.level

        # Ghost subsystems
        self.mode_timer = ModeTimer(self.level)
        self.ghost_house = GhostHouse(self.pinky, self.inky, self.clyde, self.level)
        self.rng = random.Random(42)

        # Ghost-eaten phase state
        self._ghost_eaten_timer = 0
        self._ghost_eaten_score = 0
        self._ghost_eaten_pos = (0, 0)
        self._eaten_ghosts = set()
        self._death_pending = False

        # Build PowerPellet entity list from maze grid
        self.power_pellets = self._find_power_pellets()

        # Fruit state
        self.fruit = None
        self.pellets_eaten = persistent.get("pellets_eaten", 0)
        self._fruit_spawned_at = set(persistent.get("fruit_spawned_at", []))

        # Play phase
        self.play_phase = PlayPhase.READY
        self.ready_timer = (
            READY_DURATION_START if self._is_level_start else READY_DURATION_DEATH
        )

        # Pre-render "READY!" text (skip in headless)
        if not self._headless:
            self.hud = HUD()
            font = pygame.font.Font(None, 24)
            self._ready_surface = font.render("READY!", True, (255, 255, 0))
        else:
            self.hud = None
            self._ready_surface = None

        # Sync persist dict
        self._sync_persist()

    # ------------------------------------------------------------------
    # Input
    # ------------------------------------------------------------------

    # Key-to-direction mapping (arrows + WASD)
    _KEY_MAP: dict[int, Direction] = {
        pygame.K_UP: Direction.UP,
        pygame.K_DOWN: Direction.DOWN,
        pygame.K_LEFT: Direction.LEFT,
        pygame.K_RIGHT: Direction.RIGHT,
        pygame.K_w: Direction.UP,
        pygame.K_a: Direction.LEFT,
        pygame.K_s: Direction.DOWN,
        pygame.K_d: Direction.RIGHT,
    }

    def get_event(self, event) -> None:  # noqa: ANN001
        """Route keyboard input to Pac-Man or trigger pause."""
        if event.type != pygame.KEYDOWN:
            return

        # Pause
        if event.key in (pygame.K_ESCAPE, pygame.K_p):
            self.next_state = "+paused"
            self.done = True
            return

        # Direction input -- accepted during READY (buffered) and PLAYING only
        if self.play_phase in (PlayPhase.READY, PlayPhase.PLAYING):
            direction = self._KEY_MAP.get(event.key)
            if direction is not None and self.pacman is not None:
                self.pacman.handle_input(direction)

    # ------------------------------------------------------------------
    # Update
    # ------------------------------------------------------------------

    def update(self, dt: float) -> None:
        """Advance one fixed-timestep tick."""
        if self.play_phase == PlayPhase.READY:
            self._update_ready()
        elif self.play_phase == PlayPhase.PLAYING:
            self._update_playing()
        elif self.play_phase == PlayPhase.GHOST_EATEN:
            self._update_ghost_eaten()
        elif self.play_phase == PlayPhase.DEATH:
            self._update_death()
        elif self.play_phase == PlayPhase.LEVEL_CLEAR:
            self._update_level_clear()

    def _update_ready(self) -> None:
        """Count down the READY timer, then transition to PLAYING."""
        self.ready_timer -= 1
        if self.ready_timer <= 0:
            self.play_phase = PlayPhase.PLAYING

    def _update_playing(self) -> None:
        """Main gameplay tick: movement, eating, fruit, ghosts, collisions, level clear."""
        assert self.pacman is not None
        assert self.maze is not None
        assert self.mode_timer is not None
        assert self.ghost_house is not None
        assert self.blinky is not None

        # Update power pellet flash animation
        for pp in self.power_pellets:
            pp.update()

        # Update Pac-Man movement
        self.pacman.update(self.maze)

        # --- Ghost subsystem updates ---
        # Mode timer (scatter/chase schedule, frightened countdown)
        mode_events = self.mode_timer.update(FIXED_DT, self.ghosts)

        # Update Pac-Man frightened speed based on mode timer state
        if mode_events["frightened_ended"]:
            self.pacman.set_speed_mode(eating=self.pacman._eating, frightened=False)

        # Ghost house (backup timer, bounce animation)
        house_releases = self.ghost_house.update(FIXED_DT)
        for ghost in house_releases:
            self.ghost_house.release_ghost(ghost, self.mode_timer.get_current_mode())

        # Update each ghost in order: Blinky -> Pinky -> Inky -> Clyde
        for ghost in self.ghosts:
            ghost.update(self.maze, self.pacman, self.blinky)

        # Check for ghosts that just finished re-entering the house
        # (transitioned from EATEN to HOUSE).  Only fire once per re-entry
        # by tracking which ghosts are in the _eaten_ghosts set.
        for ghost in self.ghosts:
            if ghost.mode == GhostMode.EATEN or ghost._entering_house:
                self._eaten_ghosts.add(ghost)
            elif ghost.mode == GhostMode.HOUSE and ghost in self._eaten_ghosts:
                # Ghost just transitioned: EATEN -> entering house -> HOUSE
                self._eaten_ghosts.discard(ghost)
                self.ghost_house.accept_returning_ghost(ghost)

        # Check pellet eating
        self._check_pellet_eating()

        # Collision detection (after all entities have moved)
        self._check_ghost_collisions()

        # If collision changed the phase, stop processing this tick
        if self.play_phase != PlayPhase.PLAYING:
            self._sync_persist()
            return

        # Check if Pac-Man died from a non-frightened ghost collision
        if self._death_pending:
            self._death_pending = False
            self._enter_death()
            self._sync_persist()
            return

        # Fruit spawning
        self._check_fruit_spawn()

        # Update active fruit timer
        if self.fruit is not None:
            self.fruit.update()
            if not self.fruit.active:
                self.fruit = None

        # Check fruit eating
        self._check_fruit_eating()

        # Level clear check
        if self.maze.pellets_remaining == 0:
            self._on_level_clear()

        # Sync persistent data
        self._sync_persist()

    # ------------------------------------------------------------------
    # Ghost-eaten phase
    # ------------------------------------------------------------------

    def _update_ghost_eaten(self) -> None:
        """Count down the ghost-eaten freeze timer, then resume PLAYING."""
        self._ghost_eaten_timer -= 1
        if self._ghost_eaten_timer <= 0:
            self.play_phase = PlayPhase.PLAYING

    # ------------------------------------------------------------------
    # Death phase
    # ------------------------------------------------------------------

    def _enter_death(self) -> None:
        """Transition to the DEATH play phase."""
        self.play_phase = PlayPhase.DEATH
        self._death_phase = 0  # Start with freeze
        self._death_timer = DEATH_FREEZE_FRAMES
        self._death_anim_frame = 0

    def _update_death(self) -> None:
        """Advance the death sequence through its three sub-phases."""
        self._death_timer -= 1

        if self._death_phase == 0:
            # Phase 0: Freeze -- all entities visible, nothing moves
            if self._death_timer <= 0:
                self._death_phase = 1
                self._death_timer = DEATH_ANIMATION_FRAMES
                self._death_anim_frame = 0

        elif self._death_phase == 1:
            # Phase 1: Death animation -- ghosts hidden, Pac-Man animates
            # Advance animation frame (maps elapsed frames to animation progress)
            elapsed = DEATH_ANIMATION_FRAMES - self._death_timer
            self._death_anim_frame = elapsed
            if self._death_timer <= 0:
                self._death_phase = 2
                self._death_timer = DEATH_POST_FRAMES

        elif self._death_phase == 2:
            # Phase 2: Post-death -- brief pause, then handle life loss
            if self._death_timer <= 0:
                self._on_death_complete()

    def _on_death_complete(self) -> None:
        """Handle life loss after the death animation finishes."""
        assert self.ghost_house is not None
        assert self.blinky is not None
        assert self.pacman is not None
        assert self.mode_timer is not None

        self.lives -= 1

        # Switch ghost house to global dot counter mode
        self.ghost_house.on_life_lost()

        # Suspend Cruise Elroy on life loss
        self.blinky.elroy_suspended = True

        if self.lives > 0:
            # Reset entity positions (pellet state is preserved)
            self.pacman.reset()
            for ghost in self.ghosts:
                ghost.reset()

            # Reset mode timer to start of schedule
            self.mode_timer.reset()

            # Reset ghost house for new life (re-reads ghost home positions,
            # sets up global counter)
            self.ghost_house.reset_for_life()

            # Clear eaten ghosts tracking
            self._eaten_ghosts.clear()

            # Remove active fruit
            self.fruit = None

            # Enter READY phase with shorter duration
            self.play_phase = PlayPhase.READY
            self.ready_timer = READY_DURATION_DEATH
            self._is_level_start = False
        else:
            # Game over
            self._sync_persist()
            self.done = True
            self.next_state = "game_over"

    # ------------------------------------------------------------------
    # Ghost collision detection
    # ------------------------------------------------------------------

    def _check_ghost_collisions(self) -> None:
        """Check if any ghost occupies the same tile as Pac-Man."""
        assert self.pacman is not None
        assert self.mode_timer is not None

        pac_tile = self.pacman.tile
        for ghost in self.ghosts:
            if ghost.tile != pac_tile:
                continue
            # Skip ghosts that are eaten (eyes) or inside the house
            if ghost.mode in (GhostMode.EATEN, GhostMode.HOUSE):
                continue

            if ghost.mode == GhostMode.FRIGHTENED:
                # Pac-Man eats the ghost
                score = self.mode_timer.get_ghost_eat_score()
                self._add_score(score)
                ghost.enter_eaten()

                # Enter GHOST_EATEN phase (freeze)
                self._ghost_eaten_timer = GHOST_EATEN_FREEZE_FRAMES
                self._ghost_eaten_score = score
                self._ghost_eaten_pos = (int(ghost.px), int(ghost.py))
                self.play_phase = PlayPhase.GHOST_EATEN
                return  # Only one collision per tick

            # Normal ghost (SCATTER / CHASE) -- Pac-Man dies
            self._death_pending = True
            return  # Only one collision per tick

    # ------------------------------------------------------------------
    # Pellet eating
    # ------------------------------------------------------------------

    def _check_pellet_eating(self) -> None:
        """If Pac-Man is on a pellet tile, eat it and update score."""
        assert self.pacman is not None
        assert self.maze is not None
        assert self.ghost_house is not None
        assert self.mode_timer is not None
        assert self.blinky is not None

        col, row = self.pacman.tile
        tile_type = self.maze.eat_pellet(col, row)

        if tile_type is None:
            # Not on a pellet -- ensure normal speed (preserve frightened state)
            self.pacman.set_speed_mode(
                eating=False, frightened=self.mode_timer.frightened,
            )
            return

        is_power = tile_type == POWER_PELLET

        if tile_type == PELLET:
            self._add_score(PELLET_SCORE)
            self.pacman.eat_pellet(PELLET_PAUSE_FRAMES)
        elif is_power:
            self._add_score(POWER_PELLET_SCORE)
            self.pacman.eat_pellet(POWER_PELLET_PAUSE_FRAMES)
            # Remove the matching PowerPellet entity
            self.power_pellets = [
                pp for pp in self.power_pellets
                if not (pp.col == col and pp.row == row)
            ]

        self.pellets_eaten += 1

        # Notify ghost house of pellet eaten and release any eligible ghosts
        released = self.ghost_house.on_pellet_eaten()
        for ghost in released:
            self.ghost_house.release_ghost(ghost, self.mode_timer.get_current_mode())

        # Update Cruise Elroy state
        self.blinky.update_elroy(self.maze.pellets_remaining, self.level)

        if is_power:
            # Activate frightened mode on all eligible ghosts
            self.mode_timer.enter_frightened(self.ghosts, self.rng)
            self.pacman.set_speed_mode(eating=True, frightened=True)
        else:
            self.pacman.set_speed_mode(
                eating=True, frightened=self.mode_timer.frightened,
            )

    # ------------------------------------------------------------------
    # Fruit
    # ------------------------------------------------------------------

    def _check_fruit_spawn(self) -> None:
        """Spawn fruit at the designated pellet-count thresholds."""
        for threshold in FRUIT_APPEAR_PELLETS:
            if (
                self.pellets_eaten >= threshold
                and threshold not in self._fruit_spawned_at
            ):
                self._fruit_spawned_at.add(threshold)
                self.fruit = Fruit(self.level, _FRUIT_COL, _FRUIT_ROW)

    def _check_fruit_eating(self) -> None:
        """Award fruit score if Pac-Man is on the fruit tile."""
        if self.fruit is None or not self.fruit.active:
            return
        assert self.pacman is not None

        col, row = self.pacman.tile
        if col == self.fruit.col and row == self.fruit.row:
            self._add_score(self.fruit.score)
            self.fruit.active = False
            self.fruit = None

    # ------------------------------------------------------------------
    # Level clear
    # ------------------------------------------------------------------

    def _on_level_clear(self) -> None:
        """Transition to LEVEL_CLEAR phase when all pellets are eaten."""
        self.play_phase = PlayPhase.LEVEL_CLEAR
        self._level_clear_phase = 0  # Start with freeze
        self._level_clear_timer = LEVEL_CLEAR_FREEZE_FRAMES
        self._level_clear_white = False

    def _update_level_clear(self) -> None:
        """Advance the level-clear animation through its three sub-phases.

        Phase 0 (Freeze): All entities frozen in place, everything visible.
        Phase 1 (Flash): Ghosts disappear, maze walls alternate blue/white.
        Phase 2 (Pause): Brief pause, then perform full level transition.
        """
        self._level_clear_timer -= 1

        if self._level_clear_phase == 0:
            # Phase 0: Freeze -- all entities visible, nothing moves
            if self._level_clear_timer <= 0:
                self._level_clear_phase = 1
                self._level_clear_timer = LEVEL_CLEAR_FLASH_FRAMES
                self._level_clear_white = False

        elif self._level_clear_phase == 1:
            # Phase 1: Flash -- toggle maze walls between blue and white
            elapsed = LEVEL_CLEAR_FLASH_FRAMES - self._level_clear_timer
            # Toggle every LEVEL_CLEAR_FLASH_INTERVAL frames
            if LEVEL_CLEAR_FLASH_INTERVAL > 0:
                self._level_clear_white = (
                    (elapsed // LEVEL_CLEAR_FLASH_INTERVAL) % 2 == 1
                )
            if self._level_clear_timer <= 0:
                self._level_clear_phase = 2
                self._level_clear_timer = LEVEL_CLEAR_PAUSE_FRAMES
                self._level_clear_white = False

        elif self._level_clear_phase == 2:
            # Phase 2: Pause -- then perform the level transition
            if self._level_clear_timer <= 0:
                self._complete_level_transition()

    def _complete_level_transition(self) -> None:
        """Perform a full level transition: increment level, reset all systems."""
        self.level += 1

        # Create fresh maze (all 244 pellets restored)
        self.maze = Maze(headless=self._headless)

        # Reset Pac-Man to starting position
        assert self.pacman is not None
        self.pacman.reset()
        self.pacman.set_level(self.level)

        # Create fresh ghost instances at starting positions
        self.blinky = Blinky()
        self.pinky = Pinky()
        self.inky = Inky()
        self.clyde = Clyde()
        self.ghosts = [self.blinky, self.pinky, self.inky, self.clyde]
        for ghost in self.ghosts:
            ghost.level = self.level

        # New mode timer for the new level (restarts scatter/chase from Phase 1)
        self.mode_timer = ModeTimer(self.level)

        # New ghost house with personal dot counters (NOT global counter)
        self.ghost_house = GhostHouse(self.pinky, self.inky, self.clyde, self.level)

        # Fresh RNG for frightened mode
        self.rng = random.Random(42)

        # Rebuild PowerPellet entity list from new maze
        self.power_pellets = self._find_power_pellets()

        # Reset fruit spawn state
        self.fruit = None
        self.pellets_eaten = 0
        self._fruit_spawned_at = set()

        # Clear eaten ghosts tracking
        self._eaten_ghosts = set()
        self._death_pending = False

        # Enter READY phase with level-start duration (2s)
        self._is_level_start = True
        self.play_phase = PlayPhase.READY
        self.ready_timer = READY_DURATION_START

        # Sync persistent data
        self._sync_persist()

    # ------------------------------------------------------------------
    # Scoring
    # ------------------------------------------------------------------

    def _add_score(self, points: int) -> None:
        """Add *points* to the score, checking for extra-life threshold."""
        self.score += points
        if self.score > self.high_score:
            self.high_score = self.score

        # Extra life at 10,000 points (one only)
        if not self.extra_life_awarded and self.score >= EXTRA_LIFE_SCORE:
            self.extra_life_awarded = True
            self.lives += 1

    # ------------------------------------------------------------------
    # Drawing
    # ------------------------------------------------------------------

    def draw(self, surface) -> None:  # noqa: ANN001
        """Render the playfield, entities, and HUD."""
        if self.maze is None or self.pacman is None:
            return

        # Background
        surface.fill(BLACK)

        # --- LEVEL_CLEAR phase has custom rendering ---
        if self.play_phase == PlayPhase.LEVEL_CLEAR:
            self._draw_level_clear(surface)
            # HUD is still drawn during level clear
            if self.hud is not None:
                self.hud.update(self.score, self.high_score, self.lives, self.level)
                self.hud.draw(surface)
            return

        # Maze walls (pre-rendered)
        self.maze.draw_walls(surface)

        # Pellets (power-pellet visibility driven by entity flash state)
        # Determine power-pellet visibility: visible if ANY power pellet
        # entity says it should be visible (they all flash in sync).
        pp_visible = True
        if self.power_pellets:
            pp_visible = self.power_pellets[0].visible
        self.maze.draw_pellets(surface, power_pellet_visible=pp_visible)

        # Fruit
        if self.fruit is not None:
            self.fruit.draw(surface)

        # Pac-Man and ghosts visibility depends on play phase
        if self.play_phase == PlayPhase.DEATH:
            if self._death_phase == 0:
                # Freeze: draw everything normally
                self.pacman.draw(surface)
                for ghost in self.ghosts:
                    ghost.draw(surface)
            elif self._death_phase == 1:
                # Animation: draw Pac-Man death animation, hide ghosts
                self.pacman.draw_death(
                    surface, self._death_anim_frame, DEATH_ANIMATION_FRAMES,
                )
            # Phase 2 (post-death): draw neither Pac-Man nor ghosts
        elif self.play_phase == PlayPhase.GHOST_EATEN:
            # Pac-Man hidden, ghosts visible
            for ghost in self.ghosts:
                ghost.draw(surface)
        else:
            # READY and PLAYING: draw everything
            self.pacman.draw(surface)
            for ghost in self.ghosts:
                ghost.draw(surface)

        # Ghost-eaten score popup
        if self.play_phase == PlayPhase.GHOST_EATEN:
            self._draw_ghost_eaten_score(surface)

        # HUD
        if self.hud is not None:
            self.hud.update(self.score, self.high_score, self.lives, self.level)
            self.hud.draw(surface)

        # READY phase overlay text
        if self.play_phase == PlayPhase.READY and self._ready_surface is not None:
            text_rect = self._ready_surface.get_rect(
                center=(LOGICAL_WIDTH // 2, 17 * TILE_SIZE + TILE_SIZE // 2),
            )
            surface.blit(self._ready_surface, text_rect)

    def _draw_level_clear(self, surface) -> None:  # noqa: ANN001
        """Draw the level-clear animation sequence.

        Phase 0 (Freeze): Draw maze, entities normally (no pellets remain).
        Phase 1 (Flash): Draw maze (alternating blue/white), Pac-Man only.
        Phase 2 (Pause): Draw maze (blue) only, no entities.
        """
        assert self.maze is not None
        assert self.pacman is not None

        if self._level_clear_phase == 0:
            # Freeze: draw everything normally
            self.maze.draw_walls(surface)
            self.pacman.draw(surface)
            for ghost in self.ghosts:
                ghost.draw(surface)

        elif self._level_clear_phase == 1:
            # Flash: alternate blue/white walls, draw Pac-Man only (no ghosts)
            if self._level_clear_white:
                self.maze.draw_walls_white(surface)
            else:
                self.maze.draw_walls(surface)
            self.pacman.draw(surface)

        elif self._level_clear_phase == 2:
            # Pause: draw maze (blue) only, no entities
            self.maze.draw_walls(surface)

    def _draw_ghost_eaten_score(self, surface) -> None:  # noqa: ANN001
        """Draw the score popup at the position where the ghost was eaten."""
        if self._headless:
            return
        font = pygame.font.Font(None, 18)
        text = font.render(str(self._ghost_eaten_score), True, (0, 255, 255))
        text_rect = text.get_rect(center=self._ghost_eaten_pos)
        surface.blit(text, text_rect)

    # ------------------------------------------------------------------
    # Persistence helpers
    # ------------------------------------------------------------------

    def _sync_persist(self) -> None:
        """Keep self.persist in sync with current gameplay state."""
        self.persist["score"] = self.score
        self.persist["high_score"] = self.high_score
        self.persist["lives"] = self.lives
        self.persist["level"] = self.level
        self.persist["pellets_eaten"] = self.pellets_eaten
        self.persist["extra_life_awarded"] = self.extra_life_awarded
        self.persist["fruit_spawned_at"] = list(self._fruit_spawned_at)
        self.persist["headless"] = self._headless

    # ------------------------------------------------------------------
    # Maze helpers
    # ------------------------------------------------------------------

    def _find_power_pellets(self) -> list[PowerPellet]:
        """Scan the maze grid to create PowerPellet entities."""
        assert self.maze is not None
        pellets: list[PowerPellet] = []
        for row in range(self.maze.rows):
            for col in range(self.maze.cols):
                if self.maze.grid[row][col] == POWER_PELLET:
                    pellets.append(PowerPellet(col, row))
        return pellets

    # ------------------------------------------------------------------
    # Testing support
    # ------------------------------------------------------------------

    @classmethod
    def from_snapshot(cls, snapshot: dict) -> PlayingState:
        """Construct a mid-game PlayingState from a dictionary snapshot.

        This is intended for testing: it creates a fully initialised state
        without going through the normal startup flow.

        Accepted keys (all optional with sensible defaults):
            score (int): Current score.
            high_score (int): Current high score.
            lives (int): Remaining lives.
            level (int): Current level.
            pellets_eaten (int): Count of pellets eaten this level.
            pacman_tile (tuple[int, int]): (col, row) to place Pac-Man.
            pacman_dir (Direction): Pac-Man's current direction.
            play_phase (PlayPhase | str): Current play phase.
            headless (bool): Whether to run headless (default True).
            is_level_start (bool): Whether this is a level start.
            extra_life_awarded (bool): Whether the extra life has been given.
            fruit_spawned_at (list[int]): Which thresholds have spawned fruit.
        """
        state = cls()

        headless = snapshot.get("headless", True)

        persistent: dict = {
            "score": snapshot.get("score", 0),
            "high_score": snapshot.get("high_score", 0),
            "lives": snapshot.get("lives", 3),
            "level": snapshot.get("level", 1),
            "pellets_eaten": snapshot.get("pellets_eaten", 0),
            "extra_life_awarded": snapshot.get("extra_life_awarded", False),
            "is_level_start": snapshot.get("is_level_start", True),
            "headless": headless,
            "fruit_spawned_at": snapshot.get("fruit_spawned_at", []),
        }

        state.startup(persistent)

        # Override Pac-Man position if provided
        pacman_tile = snapshot.get("pacman_tile")
        if pacman_tile is not None and state.pacman is not None:
            col, row = pacman_tile
            state.pacman.px = float(col * TILE_SIZE + TILE_SIZE // 2)
            state.pacman.py = float(row * TILE_SIZE + TILE_SIZE // 2)

        pacman_dir = snapshot.get("pacman_dir")
        if pacman_dir is not None and state.pacman is not None:
            state.pacman.direction = pacman_dir

        # Override play phase if provided
        phase = snapshot.get("play_phase")
        if phase is not None:
            if isinstance(phase, str):
                state.play_phase = PlayPhase[phase]
            else:
                state.play_phase = phase

        return state
