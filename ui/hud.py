"""
hud.py -- Heads-up display for Pac-Man.

Draws the score, high score, lives (Pac-Man icons), and level indicator
(fruit icons) around the playfield.  All text surfaces are pre-rendered
at init time; draw() only blits existing surfaces.
"""

import pygame

from settings import (
    BLACK,
    HUD_ROWS,
    LOGICAL_WIDTH,
    PAC_YELLOW,
    ROWS,
    TILE_SIZE,
    WHITE,
    get_fruit,
)


class HUD:
    """Renders score, lives, and level indicator on screen.

    Surfaces for labels and digits are created once in __init__.
    The draw() method performs only blit operations -- no font.render()
    or Surface construction happens per frame.
    """

    def __init__(self) -> None:
        # Use pygame default font (no external font file required)
        self.font = pygame.font.Font(None, 16)
        self.score_font = pygame.font.Font(None, 20)

        # Pre-render static label surfaces
        self.label_1up = self.font.render("1UP", True, WHITE)
        self.label_high_score = self.font.render("HIGH SCORE", True, WHITE)

        # Pre-render digit surfaces (0-9) for fast score composition
        self.digits: dict[int, pygame.Surface] = {}
        for d in range(10):
            self.digits[d] = self.score_font.render(str(d), True, WHITE)

        # Pre-render the Pac-Man life icon (small Pac-Man facing left)
        self._life_icon = self._make_life_icon()

        # Pre-render fruit icons keyed by fruit name
        self._fruit_icons: dict[str, pygame.Surface] = {}
        for name in (
            "cherry",
            "strawberry",
            "orange",
            "apple",
            "melon",
            "galaxian",
            "bell",
            "key",
        ):
            self._fruit_icons[name] = self._make_fruit_icon(name)

        # Displayed state
        self.score: int = 0
        self.high_score: int = 0
        self.lives: int = 3
        self.level: int = 1

    # ------------------------------------------------------------------
    # Pre-rendering helpers (called once at init)
    # ------------------------------------------------------------------

    @staticmethod
    def _make_life_icon() -> pygame.Surface:
        """Create a small Pac-Man icon facing left for the lives display."""
        size = 14
        surf = pygame.Surface((size, size), pygame.SRCALPHA)
        center = (size // 2, size // 2)
        radius = size // 2
        pygame.draw.circle(surf, PAC_YELLOW, center, radius)
        # Cut a triangular mouth facing left
        pygame.draw.polygon(
            surf,
            (0, 0, 0, 0),
            [
                center,
                (0, center[1] - 5),
                (0, center[1] + 5),
            ],
        )
        return surf.convert_alpha()

    @staticmethod
    def _fruit_color(name: str) -> tuple[int, int, int]:
        """Return an RGB color for the given fruit name."""
        colors: dict[str, tuple[int, int, int]] = {
            "cherry": (255, 0, 0),
            "strawberry": (255, 100, 100),
            "orange": (255, 165, 0),
            "apple": (0, 200, 0),
            "melon": (0, 255, 100),
            "galaxian": (0, 100, 255),
            "bell": (255, 255, 0),
            "key": (200, 200, 255),
        }
        return colors.get(name, (255, 255, 255))

    @classmethod
    def _make_fruit_icon(cls, name: str) -> pygame.Surface:
        """Create a small fruit icon surface."""
        size = 12
        surf = pygame.Surface((size, size), pygame.SRCALPHA)
        color = cls._fruit_color(name)
        pygame.draw.circle(surf, color, (size // 2, size // 2), 5)
        return surf.convert_alpha()

    # ------------------------------------------------------------------
    # Public interface
    # ------------------------------------------------------------------

    def update(self, score: int, high_score: int, lives: int, level: int) -> None:
        """Update the displayed HUD values."""
        self.score = score
        self.high_score = high_score
        self.lives = lives
        self.level = level

    def draw(self, surface: pygame.Surface) -> None:
        """Blit all HUD elements onto *surface*.

        Only uses pre-rendered surfaces -- no font.render() calls.
        """
        # -- "1UP" label and player score (top-left) --
        surface.blit(self.label_1up, (24, 0))
        self._draw_number(surface, self.score, 104, 16)

        # -- "HIGH SCORE" label and value (top-center) --
        hs_x = (LOGICAL_WIDTH - self.label_high_score.get_width()) // 2
        surface.blit(self.label_high_score, (hs_x, 0))
        self._draw_number(surface, self.high_score, LOGICAL_WIDTH // 2 + 48, 16)

        # -- Lives (bottom-left): small Pac-Man icons --
        lives_y = (ROWS + HUD_ROWS - 1) * TILE_SIZE
        for i in range(min(self.lives - 1, 5)):  # Don't show current life
            x = 24 + i * 20
            surface.blit(self._life_icon, (x, lives_y))

        # -- Level indicator (bottom-right): fruit icons --
        fruit_y = lives_y
        shown = min(self.level, 7)
        for i in range(shown):
            level_num = self.level - i
            name, _ = get_fruit(level_num)
            icon = self._fruit_icons.get(name)
            if icon is not None:
                x = LOGICAL_WIDTH - 24 - i * 20
                surface.blit(icon, (x - icon.get_width() // 2, fruit_y))

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------

    def _draw_number(self, surface: pygame.Surface, number: int, right_x: int, y: int) -> None:
        """Draw *number* right-aligned at (*right_x*, *y*) using pre-rendered digits."""
        text = str(number) if number > 0 else "00"
        x = right_x
        for ch in reversed(text):
            digit_surf = self.digits[int(ch)]
            x -= digit_surf.get_width()
            surface.blit(digit_surf, (x, y))
