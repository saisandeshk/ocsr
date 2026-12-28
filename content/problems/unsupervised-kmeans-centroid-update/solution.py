import numpy as np


def kmeans_update_centroids(
    input: np.ndarray, assignments: np.ndarray, centroids: np.ndarray
) -> np.ndarray:
    """Each center moved to the mean of its points. One without points stays.
    Returns (K, D).

    input: (N, D). assignments: (N,), the index of the center of each point.
    centroids: (K, D).
    """
    new = centroids.astype(float)  # a copy, and one that can hold a mean
    for k in range(len(new)):
        members = input[assignments == k]
        if len(members):
            new[k] = members.mean(axis=0)
    return new
