import numpy as np


def dbscan(X: np.ndarray, eps: float, min_points: int) -> np.ndarray:
    """The number of the cluster of each row of X, (N, d), or -1 for noise.

    Returns (N,).
    """
    near = np.sqrt(((X[:, None] - X[None]) ** 2).sum(axis=-1)) <= eps
    core = near.sum(axis=1) >= min_points
    labels = np.full(len(X), -1)
    clusters = 0
    for start in np.flatnonzero(core):
        if labels[start] != -1:
            continue
        labels[start] = clusters
        to_look_at = [start]
        while to_look_at:
            i = to_look_at.pop()
            if core[i]:
                new = np.flatnonzero(near[i] & (labels == -1))
                labels[new] = clusters
                to_look_at.extend(new)
        clusters += 1
    return labels
