import numpy as np


def knn_predict(
    X: np.ndarray, y: np.ndarray, queries: np.ndarray, k: int
) -> np.ndarray:
    """The mean of the k closest y, each weighted by 1 / distance.

    X: (N, d). queries: (Q, d). Returns (Q,).
    """
    distances = np.sqrt(((queries[:, None] - X[None]) ** 2).sum(axis=-1))
    nearest = np.argsort(distances, axis=1, kind="stable")[:, :k]
    d = np.take_along_axis(distances, nearest, axis=1)
    same = d == 0
    weights = np.where(same.any(axis=1, keepdims=True), same, 1 / np.where(same, 1, d))
    return (weights * y[nearest]).sum(axis=1) / weights.sum(axis=1)
