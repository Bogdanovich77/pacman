"""
core/assets.py -- Singleton asset loader for sounds and fonts.

Provides a module-level singleton via get_assets(). All sound files are
loaded at init time with graceful fallback (missing files produce None
entries, never crashes). Fonts are cached by size with fallback to the
pygame default font.

Usage:
    from core.assets import get_assets
    assets = get_assets()
    assets.init(headless=False)
    assets.play_munch()
"""

import os

import pygame

from settings import (
    CH_INTRO,
    CH_MUNCH,
    CH_SIREN,
    CH_GHOST_EATEN,
    CH_DEATH,
    CH_EXTRA_LIFE,
)

# Module-level singleton
_instance = None


class Assets:
    """Singleton asset loader for sounds and fonts."""

    def __init__(self):
        self.headless = False
        self.sounds = {}
        self.fonts = {}
        self._munch_toggle = False  # Alternates between munch_a and munch_b
        self._initialized = False

    def init(self, headless=False):
        """Initialize the asset loader.

        Args:
            headless: If True, skip all mixer/font loading (for testing).
        """
        self.headless = headless
        if headless:
            self._initialized = True
            return

        # Mixer setup
        pygame.mixer.pre_init(frequency=44100, size=-16, channels=2, buffer=512)
        if not pygame.mixer.get_init():
            pygame.mixer.init()
        pygame.mixer.set_num_channels(8)

        # Load sounds
        self._load_sounds()

        # Load fonts
        self._load_fonts()

        self._initialized = True

    def _load_sounds(self):
        """Load all sound files with graceful fallback."""
        sound_dir = os.path.join(
            os.path.dirname(os.path.dirname(__file__)), "assets", "sounds"
        )
        sound_files = {
            "intro": "intro.wav",
            "munch_a": "munch_a.wav",
            "munch_b": "munch_b.wav",
            "siren": "siren.wav",
            "power_siren": "power_siren.wav",
            "ghost_eaten": "ghost_eaten.wav",
            "death": "death.wav",
            "extra_life": "extra_life.wav",
        }
        for name, filename in sound_files.items():
            path = os.path.join(sound_dir, filename)
            try:
                self.sounds[name] = pygame.mixer.Sound(path)
            except (FileNotFoundError, pygame.error):
                self.sounds[name] = None  # Silent fallback

    def _load_fonts(self):
        """Load fonts with fallback to pygame default."""
        font_dir = os.path.join(
            os.path.dirname(os.path.dirname(__file__)), "assets", "fonts"
        )
        font_path = os.path.join(font_dir, "PressStart2P.ttf")

        for size in (8, 12, 16, 20, 24, 32, 48):
            try:
                self.fonts[size] = pygame.font.Font(font_path, size)
            except (FileNotFoundError, pygame.error):
                self.fonts[size] = pygame.font.Font(None, size)  # Default font

    def get_font(self, size=16):
        """Return a cached font at the given size.

        Falls back to pygame default font if the custom font was not loaded
        or if the requested size was not pre-loaded.
        """
        if self.headless:
            return None
        if size not in self.fonts:
            self.fonts[size] = pygame.font.Font(None, size)
        return self.fonts[size]

    def _play(self, sound_name, channel_id, loops=0):
        """Play a sound on a specific channel."""
        if self.headless or not self._initialized:
            return
        sound = self.sounds.get(sound_name)
        if sound is None:
            return
        channel = pygame.mixer.Channel(channel_id)
        channel.play(sound, loops=loops)

    def _stop_channel(self, channel_id):
        """Stop playback on a specific channel."""
        if self.headless:
            return
        pygame.mixer.Channel(channel_id).stop()

    # --- Public playback methods ---

    def play_intro(self):
        """Play the intro jingle (one-shot on CH_INTRO)."""
        self._play("intro", CH_INTRO)

    def play_munch(self):
        """Alternate between munch_a and munch_b per call."""
        name = "munch_b" if self._munch_toggle else "munch_a"
        self._munch_toggle = not self._munch_toggle
        self._play(name, CH_MUNCH)

    def play_siren(self):
        """Loop the siren sound on CH_SIREN."""
        self._play("siren", CH_SIREN, loops=-1)

    def play_power_siren(self):
        """Hard cut: stop siren, start power siren on CH_SIREN."""
        self._stop_channel(CH_SIREN)
        self._play("power_siren", CH_SIREN, loops=-1)

    def stop_power_siren(self):
        """Hard cut: stop power siren, resume normal siren."""
        self._stop_channel(CH_SIREN)
        self.play_siren()

    def play_ghost_eaten(self):
        """Play ghost-eaten sound (one-shot on CH_GHOST_EATEN)."""
        self._play("ghost_eaten", CH_GHOST_EATEN)

    def play_death(self):
        """Play death sound (one-shot on CH_DEATH)."""
        self._play("death", CH_DEATH)

    def play_extra_life(self):
        """Play extra-life sound (one-shot on CH_EXTRA_LIFE)."""
        self._play("extra_life", CH_EXTRA_LIFE)

    def stop_all(self):
        """Stop all sound channels."""
        if self.headless:
            return
        pygame.mixer.stop()


def get_assets():
    """Get the singleton Assets instance."""
    global _instance
    if _instance is None:
        _instance = Assets()
    return _instance
