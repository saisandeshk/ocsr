from collections.abc import Callable
from math import pi, sqrt


def step(u: list[float], r: float) -> list[float]:
    """All temperatures after one step. The first and the last layer stay the same."""
    inner = [b + r * (a - 2 * b + c) for a, b, c in zip(u, u[1:], u[2:])]
    return [u[0], *inner, u[-1]]


def ground(
    surface: Callable[[int], float], layers: int, r: float, steps: int
) -> list[float]:
    """The temperatures after so many steps. The top layer follows surface(k)."""
    u = [0.0] * layers
    for k in range(steps):
        u[0] = surface(k)
        u = step(u, r)
    return u


def opposite_depth(diffusivity: float, period: float) -> float:
    """The depth at which a wave of temperature arrives half a period late."""
    return sqrt(pi * diffusivity * period)
