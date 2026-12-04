"""Overrides of SDK state functions for this title (reset_book, special symbol functions, ...)."""

from game_executables import GameExecutables


class GameStateOverride(GameExecutables):
    def reset_book(self):
        super().reset_book()
