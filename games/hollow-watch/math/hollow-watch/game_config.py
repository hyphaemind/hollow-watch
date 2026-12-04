"""Math SDK configuration for this title.

Values come from ../../game.yaml through studio_math.config_builder.apply_spec. Anything set below
the apply_spec call overrides the YAML; keep such overrides rare and documented.
"""

from pathlib import Path

from src.config.config import Config
from studio_math.config_builder import apply_spec
from studio_schemas.game_schema import load_game

GAME_ROOT = Path(__file__).resolve().parents[2]


class GameConfig(Config):
    def __init__(self):
        super().__init__()
        self.spec = load_game(GAME_ROOT)
        if self.spec.errors:
            raise ValueError("game.yaml is invalid:\n" + "\n".join(str(e) for e in self.spec.errors))
        apply_spec(self, self.spec)
