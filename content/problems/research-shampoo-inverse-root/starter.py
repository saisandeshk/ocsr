import numpy as np


def matrix_power(S: np.ndarray, p: float, eps: float = 0.0) -> np.ndarray:
    """The power p of S + eps on the diagonal,
    for a symmetric matrix with eigenvalues of at least 0."""
    ...


def whiten(X: np.ndarray) -> np.ndarray:
    """The data (N, d) with mean 0, variance 1 and no correlation
    between the features."""
    ...
