import numpy as np


def correlation_matrix(X: np.ndarray) -> np.ndarray:
    """The correlation of every column of X, (N, D), with every other one, (D, D).

    0 for constant columns.
    """
    constant = X.max(axis=0) == X.min(axis=0)
    Z = np.where(constant, 0, X - X.mean(axis=0))
    Z = Z / np.where(constant, 1, np.linalg.norm(Z, axis=0))
    R = Z.T @ Z
    np.fill_diagonal(R, 1)
    return R


def twins(X: np.ndarray, limit: float = 0.95) -> list[tuple[int, int]]:
    """The pairs (i, j), i < j, of columns with a correlation of at least limit
    or at most -limit."""
    found = np.triu(np.abs(correlation_matrix(X)) >= limit, k=1)
    return [(int(i), int(j)) for i, j in np.argwhere(found)]
