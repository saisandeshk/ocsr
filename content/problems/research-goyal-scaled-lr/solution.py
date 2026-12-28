import numpy as np


def small_steps(
    w: np.ndarray, X: np.ndarray, y: np.ndarray, k: int, lr: float
) -> np.ndarray:
    """The weights after one step on each of k equal batches, one after the other.

    w: (D,). X: (N, D). y: (N,).
    """
    for A, b in zip(np.split(X, k), np.split(y, k)):
        w = w - lr * 2 / len(b) * A.T @ (A @ w - b)
    return w


def one_large_step(
    w: np.ndarray, X: np.ndarray, y: np.ndarray, k: int, lr: float
) -> np.ndarray:
    """The weights after a single step on all rows with k times the learning rate."""
    return small_steps(w, X, y, 1, k * lr)
