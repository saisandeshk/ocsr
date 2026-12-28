import numpy as np


def omp(D: np.ndarray, y: np.ndarray, k: int) -> np.ndarray:
    """x, (d,), with at most k entries that are not 0 and D x close to y.

    D: (n, d), columns of length 1. y: (n,).
    """
    ...
