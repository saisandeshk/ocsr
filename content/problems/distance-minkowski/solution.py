import numpy as np


def distances(X: np.ndarray, q: np.ndarray, p: float) -> np.ndarray:
    """The Minkowski distance of each row of X, (N, D), to q, (D,). Returns (N,)."""
    if p < 1:
        raise ValueError("p has to be at least 1")
    apart = np.abs(X - q)
    largest = apart.max(axis=1)
    if p == np.inf:
        return largest
    shares = apart / np.where(largest > 0, largest, 1)[:, None]
    return largest * (shares**p).sum(axis=1) ** (1 / p)


def nearest(X: np.ndarray, q: np.ndarray, p: float) -> int:
    """The number of the row of X, (N, D), that is closest to q, (D,)."""
    return int(np.argmin(distances(X, q, p)))
