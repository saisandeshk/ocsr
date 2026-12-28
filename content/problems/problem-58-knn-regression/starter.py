import numpy as np


def knn_predict(
    X: np.ndarray, y: np.ndarray, queries: np.ndarray, k: int
) -> np.ndarray:
    """The mean of the k closest y, each weighted by 1 / distance.

    X: (N, d). queries: (Q, d). Returns (Q,).
    """
    ...
