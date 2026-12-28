from collections.abc import Callable

import numpy as np


def one_by_one(
    X: np.ndarray, y: np.ndarray, rate: Callable[[int], float]
) -> np.ndarray:
    """The weights after each example, (N, D), with one step per row.

    X: (N, D), y: (N,), rate(n) for n = 1, 2, …
    """
    w, path = np.zeros(X.shape[1]), []
    for n, (x, target) in enumerate(zip(X, y), start=1):
        w = w - rate(n) * (x @ w - target) * x
        path.append(w)
    return np.array(path)


def mean_so_far(values: np.ndarray) -> np.ndarray:
    """The mean of the first n values, for each n. values: (N,). Returns (N,)."""
    return one_by_one(np.ones((len(values), 1)), values, lambda n: 1 / n)[:, 0]
