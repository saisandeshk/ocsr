import numpy as np


def correlation_matrix(X: np.ndarray) -> np.ndarray:
    """The correlation of every column of X, (N, D), with every other one, (D, D).

    0 for constant columns.
    """
    ...


def twins(X: np.ndarray, limit: float = 0.95) -> list[tuple[int, int]]:
    """The pairs (i, j), i < j, of columns with a correlation of at least limit
    or at most -limit."""
    ...
