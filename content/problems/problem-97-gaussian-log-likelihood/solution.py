import math

import numpy as np


def spread_distance(X: np.ndarray, mean: np.ndarray, cov: np.ndarray) -> np.ndarray:
    """The distance of each row from the mean in standard deviations.

    X: (N, d). cov: (d, d). Returns (N,).
    """
    round_cloud = np.linalg.solve(np.linalg.cholesky(cov), (X - mean).T)  # (d, N)
    return np.sqrt((round_cloud**2).sum(axis=0))


def gaussian_log_density(
    X: np.ndarray, mean: np.ndarray, cov: np.ndarray
) -> np.ndarray:
    """The logarithm of the density of the normal distribution at each row, (N,)."""
    log_det = 2 * np.log(np.diag(np.linalg.cholesky(cov))).sum()
    return -0.5 * (
        spread_distance(X, mean, cov) ** 2 + log_det + len(mean) * math.log(2 * math.pi)
    )
