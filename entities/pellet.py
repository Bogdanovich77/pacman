import pygame
from settings import TILE_SIZE, PELLET_COLOR, PELLET_SCORE, POWER_PELLET_SCORE, POWER_PELLET_FLASH_FRAMES


class Pellet:
    """A regular pellet dot."""

    def __init__(self, col, row):
        self.col = col
        self.row = row
        self.score = PELLET_SCORE
        # Center pixel position
        self.x = col * TILE_SIZE + TILE_SIZE // 2
        self.y = row * TILE_SIZE + TILE_SIZE // 2

    def draw(self, surface):
        pygame.draw.circle(surface, PELLET_COLOR, (self.x, self.y), 2)


class PowerPellet:
    """A power pellet that flashes."""

    def __init__(self, col, row):
        self.col = col
        self.row = row
        self.score = POWER_PELLET_SCORE
        self.x = col * TILE_SIZE + TILE_SIZE // 2
        self.y = row * TILE_SIZE + TILE_SIZE // 2
        self.visible = True
        self._flash_timer = 0

    def update(self):
        self._flash_timer += 1
        if self._flash_timer >= POWER_PELLET_FLASH_FRAMES:
            self._flash_timer = 0
            self.visible = not self.visible

    def draw(self, surface):
        if self.visible:
            pygame.draw.circle(surface, PELLET_COLOR, (self.x, self.y), 4)
