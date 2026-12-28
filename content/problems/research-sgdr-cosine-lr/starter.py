from collections.abc import Callable

import numpy as np


def sgdr_lr(t: int, T0: int, Tmult: int, low: float, high: float) -> float:
    """The rate at step t (0 for the first): half a cosine from high to low
    in each cycle, of T0, T0 * Tmult, ... steps."""
    ...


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
    ...
