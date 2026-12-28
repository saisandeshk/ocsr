import numpy as np


def squared_distances(X: np.ndarray, Y: np.ndarray) -> np.ndarray:
    """The squared distance of each row of X to each row of Y.

    X: (N, D). Y: (M, D). Returns (N, M).
    """
    of_x = (X * X).sum(axis=1, keepdims=True)
    of_y = (Y * Y).sum(axis=1)
    return np.maximum(of_x - 2 * X @ Y.T + of_y, 0)
