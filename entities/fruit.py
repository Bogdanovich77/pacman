import pygame
from settings import get_fruit, TILE_SIZE, FRUIT_DISPLAY_SECONDS, FPS


class Fruit:
    """Bonus fruit that appears twice per level."""

    def __init__(self, level, col, row):
        self.col = col
        self.row = row
        self.x = col * TILE_SIZE + TILE_SIZE // 2
        self.y = row * TILE_SIZE + TILE_SIZE // 2
        name, self.score = get_fruit(level)
        self.name = name
        self.active = True
        self.timer = int(FRUIT_DISPLAY_SECONDS * FPS)  # ~9-10 seconds in frames
        # Color mapping for programmatic rendering
        self._color = self._get_color(name)

    def _get_color(self, name):
        colors = {
            'cherry': (255, 0, 0),
            'strawberry': (255, 100, 100),
            'orange': (255, 165, 0),
            'apple': (0, 200, 0),
            'melon': (0, 255, 100),
            'galaxian': (0, 100, 255),
            'bell': (255, 255, 0),
            'key': (200, 200, 255),
        }
        return colors.get(name, (255, 255, 255))

    def update(self):
        if self.active:
            self.timer -= 1
            if self.timer <= 0:
                self.active = False

    def draw(self, surface):
        if not self.active:
            return
        # Simple programmatic shapes per fruit type
        pygame.draw.circle(surface, self._color, (self.x, self.y), 5)
        # Add a small highlight
        pygame.draw.circle(surface, (255, 255, 255), (self.x - 1, self.y - 1), 1)
