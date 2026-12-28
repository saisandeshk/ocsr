import math

import numpy as np


def spread_distance(X: np.ndarray, mean: np.ndarray, cov: np.ndarray) -> np.ndarray:
    """The distance of each row from the mean in standard deviations.

    X: (N, d). cov: (d, d). Returns (N,).
    """
    ...


def gaussian_log_density(
    X: np.ndarray, mean: np.ndarray, cov: np.ndarray
) -> np.ndarray:
    """The logarithm of the density of the normal distribution at each row, (N,)."""
    ...
