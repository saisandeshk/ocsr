import numpy as np


def rbf_kernel(X: np.ndarray, Z: np.ndarray, gamma: float) -> np.ndarray:
    """exp(-gamma * squared distance) for all pairs of rows, (N, M).

    X: (N, D). Z: (M, D).
    """
    squared = (X**2).sum(axis=1)[:, None] + (Z**2).sum(axis=1) - 2 * X @ Z.T
    return np.exp(-gamma * np.maximum(squared, 0))


def scale_gamma(X: np.ndarray) -> float:
    """1 / (number of columns * variance of all numbers in X)."""
    return float(1 / (X.shape[1] * X.var()))


def classify(
    X: np.ndarray, y: np.ndarray, X_new: np.ndarray, gamma: float
) -> np.ndarray:
    """0 or 1 for each new row, (M,): the class whose rows are more similar in total.

    y: (N,), 0 or 1.
    """
    K = rbf_kernel(X_new, X, gamma)
    return (K @ y > K @ (1 - y)).astype(int)
