import numpy as np


def kmeans_update_centroids(
    input: np.ndarray, assignments: np.ndarray, centroids: np.ndarray
) -> np.ndarray:
    """Each center moved to the mean of its points. One without points stays.
    Returns (K, D).

    input: (N, D). assignments: (N,), the index of the center of each point.
    centroids: (K, D).
    """
    ...
