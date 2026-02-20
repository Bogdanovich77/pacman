"""Paused overlay state.

Pushed on top of PlayingState via '+paused'.  Draws a semi-transparent
black overlay and centered "PAUSED" text.  Pops itself on Escape or P
to resume the game underneath.
"""

from __future__ import annotations

import pygame

from core.state_manager import GameState
from settings import BLACK, LOGICAL_HEIGHT, LOGICAL_WIDTH, WHITE


class PausedState(GameState):
    """Translucent pause overlay -- drawn on top of the play state stack."""

    def __init__(self) -> None:
        super().__init__()

    def startup(self, persistent: dict) -> None:
        super().startup(persistent)
        font = pygame.font.Font(None, 48)
        self.pause_text = font.render("PAUSED", True, WHITE)

        # Semi-transparent overlay
        self.overlay = pygame.Surface((LOGICAL_WIDTH, LOGICAL_HEIGHT))
        self.overlay.fill(BLACK)
        self.overlay.set_alpha(128)

    def get_event(self, event) -> None:
        if event.type == pygame.KEYDOWN:
            if event.key in (pygame.K_ESCAPE, pygame.K_p):
                # Pop this state to resume the underlying state
                self.done = True
                self.next_state = None  # None = pop to previous state

    def update(self, dt: float) -> None:
        pass  # Nothing updates while paused

    def draw(self, surface) -> None:
        # Draw overlay on top of whatever is below
        # (PlayingState draws first due to the stack)
        surface.blit(self.overlay, (0, 0))

        # Draw PAUSED text centered
        text_rect = self.pause_text.get_rect(
            center=(LOGICAL_WIDTH // 2, LOGICAL_HEIGHT // 2)
        )
        surface.blit(self.pause_text, text_rect)
