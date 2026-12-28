import numpy as np


def first_direction(X: np.ndarray, center: bool = True) -> np.ndarray:
    """The direction of length 1, (D,), along which the rows of X have the largest
    squares. X: (N, D)."""
    if center:
        X = X - X.mean(axis=0)
    v = np.linalg.eigh(X.T @ X)[1][:, -1]
    return v * np.sign(v[np.abs(v).round(9).argmax()])
