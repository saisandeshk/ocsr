import numpy as np


def bernoulli_fit(
    X: np.ndarray, y: np.ndarray, alpha: float = 1.0
) -> tuple[np.ndarray, np.ndarray]:
    """(shares, p): how frequent each class is, (K,), and each word in it, (K, D).

    X: (N, D), 0 or 1. y: (N,).
    """
    ...


def bernoulli_posteriors(
    X: np.ndarray, shares: np.ndarray, p: np.ndarray
) -> np.ndarray:
    """The probability of each class for each row, (N, K). X: (N, D), 0 or 1."""
    ...
