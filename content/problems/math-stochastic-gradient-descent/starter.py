from collections.abc import Callable

import numpy as np


def one_by_one(
    X: np.ndarray, y: np.ndarray, rate: Callable[[int], float]
) -> np.ndarray:
    """The weights after each example, (N, D), with one step per row.

    X: (N, D), y: (N,), rate(n) for n = 1, 2, …
    """
    ...


def mean_so_far(values: np.ndarray) -> np.ndarray:
    """The mean of the first n values, for each n. values: (N,). Returns (N,)."""
    ...
