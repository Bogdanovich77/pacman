"""Game Over state with high score entry.

Displays "GAME OVER" for ~2 seconds, then presents an arcade-style
3-character initials entry screen if the player's score qualifies for
the top 10.  Finally shows the high score table before returning to
the title screen.

Phases:
    GAME_OVER_DISPLAY  -- "GAME OVER" centered (~120 frames / 2s)
    SCORE_ENTRY        -- 3-char initials input (skipped if not a high score)
    HIGH_SCORE_TABLE   -- Top 10 list, Enter returns to title
"""

from __future__ import annotations

from enum import Enum, auto

import pygame

from core.state_manager import GameState
from settings import (
    BLACK,
    BLINKY_RED,
    GHOST_SCARED,
    LOGICAL_HEIGHT,
    LOGICAL_WIDTH,
    PAC_YELLOW,
    WHITE,
)
from ui.high_scores import add_high_score, is_high_score, load_high_scores

# Duration of the "GAME OVER" splash in frames (60 fps -> ~2s)
GAME_OVER_DISPLAY_FRAMES = 120

# Letters available for initials entry
_ALPHABET = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"
_NUM_INITIALS = 3


class _Phase(Enum):
    GAME_OVER_DISPLAY = auto()
    SCORE_ENTRY = auto()
    HIGH_SCORE_TABLE = auto()


class GameOverState(GameState):
    """Game-over screen with optional high-score initials entry."""

    def __init__(self) -> None:
        super().__init__()

    # ------------------------------------------------------------------
    # Lifecycle
    # ------------------------------------------------------------------

    def startup(self, persistent: dict) -> None:
        super().startup(persistent)

        self.score: int = persistent.get("score", 0)
        self.level: int = persistent.get("level", 1)
        self.qualifies: bool = is_high_score(self.score)

        # Phase management
        self.phase = _Phase.GAME_OVER_DISPLAY
        self.phase_timer = 0

        # Initials entry state
        self.initials: list[int] = [0, 0, 0]  # Indices into _ALPHABET
        self.cursor_pos: int = 0
        self.cursor_blink_timer: int = 0
        self.cursor_visible: bool = True

        # High score list (populated after entry or on direct display)
        self.high_scores: list[dict] = []

        # Pre-render all text surfaces
        self._pre_render()

    def _pre_render(self) -> None:
        """Create all text surfaces used across phases."""
        self.font_large = pygame.font.Font(None, 48)
        self.font_medium = pygame.font.Font(None, 24)
        self.font_small = pygame.font.Font(None, 18)
        self.font_initials = pygame.font.Font(None, 64)

        # Phase 1: GAME OVER text
        self.game_over_text = self.font_large.render(
            "GAME OVER", True, BLINKY_RED
        )

        # Phase 2: Score entry header and score display
        self.enter_initials_text = self.font_medium.render(
            "ENTER YOUR INITIALS", True, WHITE
        )
        self.score_text = self.font_medium.render(
            f"SCORE: {self.score:>8d}", True, PAC_YELLOW
        )

        # Pre-render all alphabet characters at the large initials size
        self.letter_surfaces: dict[str, pygame.Surface] = {}
        for ch in _ALPHABET:
            self.letter_surfaces[ch] = self.font_initials.render(
                ch, True, PAC_YELLOW
            )
        # Highlighted (current cursor position) variant
        self.letter_surfaces_highlight: dict[str, pygame.Surface] = {}
        for ch in _ALPHABET:
            self.letter_surfaces_highlight[ch] = self.font_initials.render(
                ch, True, WHITE
            )

        # Underscore for cursor indicator
        self.underscore_surface = self.font_initials.render(
            "_", True, WHITE
        )

        # Phase 3: header
        self.hs_header_text = self.font_medium.render(
            "HIGH SCORES", True, WHITE
        )
        self.continue_text = self.font_medium.render(
            "PRESS ENTER TO CONTINUE", True, WHITE
        )

        # Pre-render rank labels (1. through 10.)
        self.rank_surfaces: list[pygame.Surface] = []
        for i in range(1, 11):
            self.rank_surfaces.append(
                self.font_small.render(f"{i:2d}.", True, WHITE)
            )

    # ------------------------------------------------------------------
    # Events
    # ------------------------------------------------------------------

    def get_event(self, event) -> None:
        if event.type != pygame.KEYDOWN:
            return

        if self.phase == _Phase.GAME_OVER_DISPLAY:
            # No input during the game-over splash
            return

        if self.phase == _Phase.SCORE_ENTRY:
            self._handle_score_entry_input(event.key)
            return

        if self.phase == _Phase.HIGH_SCORE_TABLE:
            if event.key in (pygame.K_RETURN, pygame.K_KP_ENTER):
                self.done = True
                self.next_state = "title"

    def _handle_score_entry_input(self, key: int) -> None:
        """Process a key press during the initials-entry phase."""
        if key == pygame.K_UP:
            # Cycle forward: A -> B -> ... -> Z -> A
            self.initials[self.cursor_pos] = (
                (self.initials[self.cursor_pos] + 1) % len(_ALPHABET)
            )
        elif key == pygame.K_DOWN:
            # Cycle backward: Z -> Y -> ... -> A -> Z
            self.initials[self.cursor_pos] = (
                (self.initials[self.cursor_pos] - 1) % len(_ALPHABET)
            )
        elif key == pygame.K_RIGHT:
            # Next position (wrap 2 -> 0)
            self.cursor_pos = (self.cursor_pos + 1) % _NUM_INITIALS
        elif key == pygame.K_LEFT:
            # Previous position (wrap 0 -> 2)
            self.cursor_pos = (self.cursor_pos - 1) % _NUM_INITIALS
        elif key in (pygame.K_RETURN, pygame.K_KP_ENTER):
            # Confirm initials and save
            name = "".join(_ALPHABET[i] for i in self.initials)
            self.high_scores = add_high_score(name, self.score, self.level)
            self._pre_render_high_score_rows()
            self.phase = _Phase.HIGH_SCORE_TABLE

    # ------------------------------------------------------------------
    # Update
    # ------------------------------------------------------------------

    def update(self, dt: float) -> None:
        if self.phase == _Phase.GAME_OVER_DISPLAY:
            self.phase_timer += 1
            if self.phase_timer >= GAME_OVER_DISPLAY_FRAMES:
                if self.qualifies:
                    self.phase = _Phase.SCORE_ENTRY
                else:
                    self.high_scores = load_high_scores()
                    self._pre_render_high_score_rows()
                    self.phase = _Phase.HIGH_SCORE_TABLE

        elif self.phase == _Phase.SCORE_ENTRY:
            # Blink cursor underscore (~0.5s toggle)
            self.cursor_blink_timer += 1
            if self.cursor_blink_timer >= 30:
                self.cursor_blink_timer = 0
                self.cursor_visible = not self.cursor_visible

    # ------------------------------------------------------------------
    # Drawing
    # ------------------------------------------------------------------

    def draw(self, surface) -> None:
        surface.fill(BLACK)

        if self.phase == _Phase.GAME_OVER_DISPLAY:
            self._draw_game_over(surface)
        elif self.phase == _Phase.SCORE_ENTRY:
            self._draw_score_entry(surface)
        elif self.phase == _Phase.HIGH_SCORE_TABLE:
            self._draw_high_score_table(surface)

    def _draw_game_over(self, surface: pygame.Surface) -> None:
        """Draw the centered 'GAME OVER' text."""
        rect = self.game_over_text.get_rect(
            center=(LOGICAL_WIDTH // 2, LOGICAL_HEIGHT // 2)
        )
        surface.blit(self.game_over_text, rect)

    def _draw_score_entry(self, surface: pygame.Surface) -> None:
        """Draw the initials entry UI."""
        cx = LOGICAL_WIDTH // 2

        # "ENTER YOUR INITIALS" header
        rect = self.enter_initials_text.get_rect(centerx=cx, y=120)
        surface.blit(self.enter_initials_text, rect)

        # Score display
        rect = self.score_text.get_rect(centerx=cx, y=170)
        surface.blit(self.score_text, rect)

        # Three large initial characters
        # Calculate total width for centering: 3 letters with spacing
        letter_w = self.font_initials.size("W")[0]  # Use widest char for spacing
        spacing = 20
        total_w = _NUM_INITIALS * letter_w + (_NUM_INITIALS - 1) * spacing
        start_x = cx - total_w // 2

        y_letters = 250
        y_underscore = y_letters + self.font_initials.get_height() - 4

        for i in range(_NUM_INITIALS):
            ch = _ALPHABET[self.initials[i]]
            x = start_x + i * (letter_w + spacing)

            if i == self.cursor_pos:
                # Highlighted letter
                letter_surf = self.letter_surfaces_highlight[ch]
                letter_rect = letter_surf.get_rect(centerx=x + letter_w // 2, y=y_letters)
                surface.blit(letter_surf, letter_rect)
                # Blinking underscore
                if self.cursor_visible:
                    us_rect = self.underscore_surface.get_rect(
                        centerx=x + letter_w // 2, y=y_underscore
                    )
                    surface.blit(self.underscore_surface, us_rect)
            else:
                letter_surf = self.letter_surfaces[ch]
                letter_rect = letter_surf.get_rect(centerx=x + letter_w // 2, y=y_letters)
                surface.blit(letter_surf, letter_rect)

        # Instructions
        arrows_text = self.font_small.render(
            "UP/DOWN: CHANGE   LEFT/RIGHT: MOVE   ENTER: CONFIRM",
            True,
            GHOST_SCARED,
        )
        rect = arrows_text.get_rect(centerx=cx, y=400)
        surface.blit(arrows_text, rect)

    def _draw_high_score_table(self, surface: pygame.Surface) -> None:
        """Draw the top 10 high score list."""
        cx = LOGICAL_WIDTH // 2

        # Header
        rect = self.hs_header_text.get_rect(centerx=cx, y=60)
        surface.blit(self.hs_header_text, rect)

        # Score rows
        y = 110
        for i, entry in enumerate(self.high_scores[:10]):
            # Rank
            surface.blit(self.rank_surfaces[i], (100, y))

            # Name and score -- use pre-rendered rows if available
            if hasattr(self, "_hs_name_surfaces") and i < len(self._hs_name_surfaces):
                surface.blit(self._hs_name_surfaces[i], (140, y))
                surface.blit(self._hs_score_surfaces[i], (220, y))
                surface.blit(self._hs_level_surfaces[i], (330, y))
            else:
                name_surf = self.font_small.render(entry["name"], True, PAC_YELLOW)
                score_surf = self.font_small.render(
                    f"{entry['score']:>8d}", True, WHITE
                )
                level_surf = self.font_small.render(
                    f"L{entry['level']:>2d}", True, GHOST_SCARED
                )
                surface.blit(name_surf, (140, y))
                surface.blit(score_surf, (220, y))
                surface.blit(level_surf, (330, y))
            y += 24

        if not self.high_scores:
            no_scores = self.font_small.render(
                "NO SCORES YET", True, GHOST_SCARED
            )
            surface.blit(
                no_scores,
                no_scores.get_rect(centerx=cx, y=y),
            )

        # Continue prompt
        rect = self.continue_text.get_rect(centerx=cx, y=500)
        surface.blit(self.continue_text, rect)

    def _pre_render_high_score_rows(self) -> None:
        """Pre-render name/score/level surfaces for the high score table."""
        self._hs_name_surfaces: list[pygame.Surface] = []
        self._hs_score_surfaces: list[pygame.Surface] = []
        self._hs_level_surfaces: list[pygame.Surface] = []
        for entry in self.high_scores[:10]:
            self._hs_name_surfaces.append(
                self.font_small.render(entry["name"], True, PAC_YELLOW)
            )
            self._hs_score_surfaces.append(
                self.font_small.render(
                    f"{entry['score']:>8d}", True, WHITE
                )
            )
            self._hs_level_surfaces.append(
                self.font_small.render(
                    f"L{entry['level']:>2d}", True, GHOST_SCARED
                )
            )
