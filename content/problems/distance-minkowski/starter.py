import numpy as np


def distances(X: np.ndarray, q: np.ndarray, p: float) -> np.ndarray:
    """The Minkowski distance of each row of X, (N, D), to q, (D,). Returns (N,)."""
    ...


def nearest(X: np.ndarray, q: np.ndarray, p: float) -> int:
    """The number of the row of X, (N, D), that is closest to q, (D,)."""
    ...
