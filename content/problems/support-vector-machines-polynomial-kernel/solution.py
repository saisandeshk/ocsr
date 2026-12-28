import math

import numpy as np


def polynomial_kernel(
    X: np.ndarray, Z: np.ndarray, degree: int = 2, coef0: float = 1.0
) -> np.ndarray:
    """(x · z + coef0) ** degree for all pairs of rows, (N, M). X: (N, D). Z: (M, D)."""
    return (X @ Z.T + coef0) ** degree


def expand(X: np.ndarray) -> np.ndarray:
    """The columns whose dot products are the kernel of degree 2
    with coef0 = 1: (N, (D + 1)(D + 2) / 2)."""
    i, j = np.triu_indices(X.shape[1], k=1)
    root = math.sqrt(2)
    return np.hstack([np.ones((len(X), 1)), root * X, X**2, root * X[:, i] * X[:, j]])


def how_many(D: int, degree: int) -> int:
    """The number of products of up to `degree` of D columns, with the constant."""
    return math.comb(D + degree, degree)
