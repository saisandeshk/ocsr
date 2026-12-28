import math
from collections.abc import Callable

import numpy as np


def sgdr_lr(t: int, T0: int, Tmult: int, low: float, high: float) -> float:
    """The rate at step t (0 for the first): half a cosine from high to low
    in each cycle, of T0, T0 * Tmult, ... steps."""
    if Tmult == 1:
        t %= T0
    while t >= T0:
        t -= T0
        T0 *= Tmult
    return low + 0.5 * (high - low) * (1 + math.cos(math.pi * t / T0))


def snapshots(
    w: np.ndarray,
    grad: Callable[[np.ndarray], np.ndarray],
    T0: int,
    Tmult: int,
    cycles: int,
    low: float,
    high: float,
) -> np.ndarray:
    """The weights at the end of each cycle, (cycles, D), of plain descent from w (D,).

    grad: (D,) -> (D,).
    """
    ends, t = np.zeros((cycles, len(w))), 0
    for i in range(cycles):
        for _ in range(T0 * Tmult**i):
            w = w - sgdr_lr(t, T0, Tmult, low, high) * grad(w)
            t += 1
        ends[i] = w
    return ends
