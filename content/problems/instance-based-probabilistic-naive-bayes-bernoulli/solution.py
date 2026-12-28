import numpy as np


def bernoulli_fit(
    X: np.ndarray, y: np.ndarray, alpha: float = 1.0
) -> tuple[np.ndarray, np.ndarray]:
    """(shares, p): how frequent each class is, (K,), and each word in it, (K, D).

    X: (N, D), 0 or 1. y: (N,).
    """
    counts = np.bincount(y)
    members = np.eye(len(counts))[y]
    p = (members.T @ X + alpha) / (counts[:, None] + 2 * alpha)
    return counts / len(y), p


def bernoulli_posteriors(
    X: np.ndarray, shares: np.ndarray, p: np.ndarray
) -> np.ndarray:
    """The probability of each class for each row, (N, K). X: (N, D), 0 or 1."""
    logs = np.log(shares) + X @ np.log(p).T + (1 - X) @ np.log(1 - p).T
    parts = np.exp(logs - logs.max(axis=1, keepdims=True))
    return parts / parts.sum(axis=1, keepdims=True)
