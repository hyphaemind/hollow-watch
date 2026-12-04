"""Entry point used by the SDK simulation runner (run_spin / run_freespin)."""

from game_override import GameStateOverride


class GameState(GameStateOverride):
    def run_spin(self, sim, simulation_seed=None):
        self.studio_run_spin(sim)

    def run_freespin(self):
        self.studio_run_freespin()
