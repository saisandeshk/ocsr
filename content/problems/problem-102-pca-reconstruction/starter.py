import numpy as np


def normal_directions(X: np.ndarray, k: int) -> tuple[np.ndarray, np.ndarray]:
    """The mean (d,) and the k directions of the largest spread as columns, (d, k).

    X: (N, d).
    """
    ...


def rebuild(X: np.ndarray, mean: np.ndarray, V: np.ndarray) -> np.ndarray:
    """The rows, (N, d), made again from their coordinates along
    the columns of V, (d, k)."""
    ...


def strangeness(X: np.ndarray, mean: np.ndarray, V: np.ndarray) -> np.ndarray:
    """The squared distance of each row from its rebuilt version, (N,)."""
    ...
