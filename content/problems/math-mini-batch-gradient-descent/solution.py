import numpy as np


def example_gradients(X: np.ndarray, y: np.ndarray, w: np.ndarray) -> np.ndarray:
    """The gradient of (x w - y)^2 for each example on its own.

    X: (N, D), y: (N,), w: (D,). Returns (N, D).
    """
    return 2 * (X @ w - y)[:, None] * X


def batch_error(X: np.ndarray, y: np.ndarray, w: np.ndarray, size: int) -> float:
    """How far the mean gradient of a random batch of this size typically
    is from that of all examples."""
    G = example_gradients(X, y, w)
    N = len(G)
    spread = ((G - G.mean(axis=0)) ** 2).sum(axis=1).mean()
    return float(np.sqrt(spread / size * (N - size) / (N - 1)))
