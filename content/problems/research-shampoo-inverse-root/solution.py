import numpy as np


def matrix_power(S: np.ndarray, p: float, eps: float = 0.0) -> np.ndarray:
    """The power p of S + eps on the diagonal,
    for a symmetric matrix with eigenvalues of at least 0."""
    values, vectors = np.linalg.eigh(S)
    rounding = 1e-14 * max(values.max(), 0)
    values = np.where(values < rounding, 0, values) + eps
    if p < 0 and (values == 0).any():
        raise ValueError("a negative power of an eigenvalue of 0")
    return vectors * values**p @ vectors.T


def whiten(X: np.ndarray) -> np.ndarray:
    """The data (N, d) with mean 0, variance 1 and no correlation
    between the features."""
    centered = X - X.mean(axis=0)
    return centered @ matrix_power(centered.T @ centered / len(X), -0.5)
