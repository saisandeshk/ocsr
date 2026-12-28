import numpy as np


def normal_directions(X: np.ndarray, k: int) -> tuple[np.ndarray, np.ndarray]:
    """The mean (d,) and the k directions of the largest spread as columns, (d, k).

    X: (N, d).
    """
    mean = X.mean(axis=0)
    Vt = np.linalg.svd(X - mean, full_matrices=False)[2]
    return mean, Vt[:k].T


def rebuild(X: np.ndarray, mean: np.ndarray, V: np.ndarray) -> np.ndarray:
    """The rows, (N, d), made again from their coordinates along
    the columns of V, (d, k)."""
    return (X - mean) @ V @ V.T + mean


def strangeness(X: np.ndarray, mean: np.ndarray, V: np.ndarray) -> np.ndarray:
    """The squared distance of each row from its rebuilt version, (N,)."""
    return ((X - rebuild(X, mean, V)) ** 2).sum(axis=1)
