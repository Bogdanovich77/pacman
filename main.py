"""Pac-Man — entry point.

Run with:  python main.py
"""

from __future__ import annotations

from core.game import Game
from states.title import TitleState
from states.playing import PlayingState
from states.paused import PausedState
from states.game_over import GameOverState


def main() -> None:
    game = Game(headless=False)
    game.register_states({
        "title": TitleState(),
        "playing": PlayingState(),
        "paused": PausedState(),
        "game_over": GameOverState(),
    })
    game.set_state("title")
    game.run()


if __name__ == "__main__":
    main()
