import numpy as np


def rbf_kernel(X: np.ndarray, Z: np.ndarray, gamma: float) -> np.ndarray:
    """exp(-gamma * squared distance) for all pairs of rows, (N, M).

    X: (N, D). Z: (M, D).
    """
    ...


def scale_gamma(X: np.ndarray) -> float:
    """1 / (number of columns * variance of all numbers in X)."""
    ...


def classify(
    X: np.ndarray, y: np.ndarray, X_new: np.ndarray, gamma: float
) -> np.ndarray:
    """0 or 1 for each new row, (M,): the class whose rows are more similar in total.

    y: (N,), 0 or 1.
    """
    ...
