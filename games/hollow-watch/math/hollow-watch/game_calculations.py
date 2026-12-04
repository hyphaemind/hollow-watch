"""Calculation layer: studio mechanics on top of the SDK executables (same chain as the SDK samples)."""

from src.executables.executables import Executables
from studio_math.mechanics.base import StudioMechanics


class GameCalculations(StudioMechanics, Executables):
    """Shared evaluation (lines/ways/scatter/cluster, tumbles, free spins) comes from StudioMechanics."""
