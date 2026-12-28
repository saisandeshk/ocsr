import numpy as np


def kmeans_assign(input: np.ndarray, centroids: np.ndarray) -> np.ndarray:
    """The index of the nearest center for each point.

    input: (N, D). centroids: (K, D). Returns (N,).
    """
    squared = ((input[:, None] - centroids) ** 2).sum(axis=2)  # (N, K)
    return squared.argmin(axis=1)
