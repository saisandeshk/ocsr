from collections.abc import Callable
from math import pi, sqrt


def step(u: list[float], r: float) -> list[float]:
    """All temperatures after one step. The first and the last layer stay the same."""
    ...


def ground(
    surface: Callable[[int], float], layers: int, r: float, steps: int
) -> list[float]:
    """The temperatures after so many steps. The top layer follows surface(k)."""
    ...


def opposite_depth(diffusivity: float, period: float) -> float:
    """The depth at which a wave of temperature arrives half a period late."""
    ...
