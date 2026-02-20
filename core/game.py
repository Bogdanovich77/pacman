"""Game class — owns the main loop, display, clock, and StateManager.

Supports headless mode (``Game(headless=True)``) for automated testing:
no display, mixer, or clock are created.  Use :meth:`tick` to advance
one fixed-DT step and inspect the current state.
"""

from __future__ import annotations

import pygame

from settings import (
    BLACK,
    FIXED_DT,
    LOGICAL_HEIGHT,
    LOGICAL_WIDTH,
    MAX_FRAME_TIME,
)
from core.state_manager import StateManager


class Game:
    """Top-level object that drives the game loop and owns the display.

    Args:
        headless: When ``True``, skip all display/mixer initialisation.
            Useful for unit tests that call :meth:`tick` directly.
    """

    def __init__(self, headless: bool = False) -> None:
        self.headless = headless
        self.running = True
        self.clock: pygame.time.Clock | None = None
        self.screen: pygame.Surface | None = None
        self.state_manager = StateManager()
        self.accumulator = 0.0

        if not headless:
            pygame.mixer.pre_init(
                frequency=44100, size=-16, channels=2, buffer=512
            )
            pygame.init()
            self.screen = pygame.display.set_mode(
                (LOGICAL_WIDTH, LOGICAL_HEIGHT),
                pygame.SCALED | pygame.RESIZABLE,
                vsync=1,
            )
            pygame.display.set_caption("PAC-MAN")
            self.clock = pygame.time.Clock()

    # ------------------------------------------------------------------
    # State registration helpers
    # ------------------------------------------------------------------

    def register_states(self, state_dict: dict) -> None:
        """Register multiple states at once.

        Args:
            state_dict: Mapping of ``{name: GameState}`` pairs.
        """
        for name, state in state_dict.items():
            self.state_manager.register_state(name, state)

    def set_state(self, name: str, persistent: dict | None = None) -> None:
        """Convenience wrapper around :pymethod:`StateManager.set_state`."""
        self.state_manager.set_state(name, persistent)

    # ------------------------------------------------------------------
    # Main loop
    # ------------------------------------------------------------------

    def run(self) -> None:
        """Run the main game loop until :attr:`running` is ``False``.

        Uses a fixed-timestep accumulator:
        * ``clock.tick(120)`` caps the *polling* rate (not the logic rate).
        * Logic updates happen in fixed ``FIXED_DT`` steps inside the
          accumulator loop, guaranteeing deterministic 60 Hz updates
          regardless of frame rate.
        """
        while self.running:
            # --- Real elapsed time ---
            real_dt = (
                self.clock.tick(120) / 1000.0 if self.clock else FIXED_DT
            )
            self.accumulator += min(real_dt, MAX_FRAME_TIME)

            # --- Event handling (must pump every frame) ---
            if not self.headless:
                for event in pygame.event.get():
                    if event.type == pygame.QUIT:
                        self.running = False
                    else:
                        self.state_manager.get_event(event)

            # --- Fixed-timestep logic updates ---
            while self.accumulator >= FIXED_DT:
                self.state_manager.update(FIXED_DT)
                self.accumulator -= FIXED_DT

            # --- Render ---
            if not self.headless and self.screen:
                self.screen.fill(BLACK)
                self.state_manager.draw(self.screen)
                pygame.display.flip()

        if not self.headless:
            pygame.quit()

    # ------------------------------------------------------------------
    # Testing helper
    # ------------------------------------------------------------------

    def tick(self):
        """Advance exactly one fixed-DT step.  For testing.

        Returns:
            The current :class:`~core.state_manager.GameState` (top of
            stack), or ``None`` if the stack is empty.
        """
        if not self.headless:
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    self.running = False
                else:
                    self.state_manager.get_event(event)

        self.state_manager.update(FIXED_DT)
        return self.state_manager.get_state()
