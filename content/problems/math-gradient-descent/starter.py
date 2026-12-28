from collections.abc import Callable

import numpy as np


def descend(
    grad: Callable[[np.ndarray], np.ndarray], x: np.ndarray, rate: float, steps: int
) -> np.ndarray:
    """The path of gradient descent from x, (N,), start included.

    Returns (steps + 1, N).
    """
    ...


def rates(H: np.ndarray) -> tuple[float, float]:
    """The largest and the best learning rate in a valley with the second
    derivatives H, (N, N)."""
    ...
