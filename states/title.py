"""Title screen state.

Displays the PAC-MAN logo, a high score table, and a blinking
"PRESS ENTER TO START" prompt.  Transitions to the playing state
on Enter/Return.
"""

from __future__ import annotations

import pygame

from core.state_manager import GameState
from settings import BLACK, GHOST_SCARED, LOGICAL_WIDTH, PAC_YELLOW, WHITE
from ui.high_scores import load_high_scores


class TitleState(GameState):
    """Attract / title screen shown at launch and after game-over."""

    def __init__(self) -> None:
        super().__init__()

    def startup(self, persistent: dict) -> None:
        super().startup(persistent)
        self.font_large = pygame.font.Font(None, 48)
        self.font_medium = pygame.font.Font(None, 24)
        self.font_small = pygame.font.Font(None, 18)

        # Pre-render static text surfaces
        self.title_text = self.font_large.render("PAC-MAN", True, PAC_YELLOW)
        self.prompt_text = self.font_medium.render(
            "PRESS ENTER TO START", True, WHITE
        )

        # Load high scores
        self.high_scores = load_high_scores()

        # Blink timer for prompt
        self.blink_timer = 0
        self.show_prompt = True

    def get_event(self, event) -> None:
        if event.type == pygame.KEYDOWN:
            if event.key in (pygame.K_RETURN, pygame.K_KP_ENTER):
                self.done = True
                self.next_state = "playing"

    def update(self, dt: float) -> None:
        # Blink the prompt text (toggle every ~0.5s at 60 fps)
        self.blink_timer += 1
        if self.blink_timer >= 30:
            self.blink_timer = 0
            self.show_prompt = not self.show_prompt

    def draw(self, surface) -> None:
        surface.fill(BLACK)

        # Title
        title_rect = self.title_text.get_rect(
            centerx=LOGICAL_WIDTH // 2, y=60
        )
        surface.blit(self.title_text, title_rect)

        # High scores header
        hs_header = self.font_medium.render("HIGH SCORES", True, WHITE)
        surface.blit(
            hs_header,
            hs_header.get_rect(centerx=LOGICAL_WIDTH // 2, y=140),
        )

        # High score list
        y = 180
        for i, entry in enumerate(self.high_scores[:10]):
            rank = self.font_small.render(f"{i + 1:2d}.", True, WHITE)
            name = self.font_small.render(entry["name"], True, PAC_YELLOW)
            score = self.font_small.render(
                f"{entry['score']:>8d}", True, WHITE
            )
            surface.blit(rank, (100, y))
            surface.blit(name, (140, y))
            surface.blit(score, (220, y))
            y += 24

        if not self.high_scores:
            no_scores = self.font_small.render(
                "NO SCORES YET", True, GHOST_SCARED
            )
            surface.blit(
                no_scores,
                no_scores.get_rect(centerx=LOGICAL_WIDTH // 2, y=y),
            )

        # Blinking prompt
        if self.show_prompt:
            prompt_rect = self.prompt_text.get_rect(
                centerx=LOGICAL_WIDTH // 2, y=500
            )
            surface.blit(self.prompt_text, prompt_rect)
