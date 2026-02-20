"""Shared pytest fixtures for Pac-Man tests.

All fixtures run in headless mode -- no pygame display or mixer is initialized.
"""

import random
import sys
from pathlib import Path

import pytest

# Ensure the project root is on sys.path so imports like `from core.game import Game` work.
_PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(_PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(_PROJECT_ROOT))


@pytest.fixture
def headless_game():
    """Create a Game instance in headless mode (no display/mixer)."""
    from core.game import Game

    return Game(headless=True)


@pytest.fixture
def playing_state():
    """Create a PlayingState via from_snapshot() with sensible defaults.

    Returns a fully initialized PlayingState in headless mode with the
    play phase set to PLAYING so tests can immediately interact with it.
    """
    from states.playing import PlayingState, PlayPhase

    return PlayingState.from_snapshot({
        "headless": True,
        "play_phase": PlayPhase.PLAYING,
    })


@pytest.fixture
def seeded_rng():
    """Deterministic random.Random(42) for repeatable test sequences."""
    return random.Random(42)
