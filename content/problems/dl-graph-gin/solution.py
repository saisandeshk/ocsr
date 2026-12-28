from typing import Literal

import numpy as np


def gather(
    X: np.ndarray, A: np.ndarray, how: Literal["sum", "mean", "max"]
) -> np.ndarray:
    """What each node gets from its neighbors, (N, D). X is (N, D), A (N, N)."""
    degree = A.sum(axis=1, keepdims=True)
    if how == "max":
        largest = np.where(A[:, :, None] > 0, X, -np.inf).max(axis=1)
        return np.where(degree > 0, largest, 0)
    total = A @ X
    return total / np.maximum(degree, 1) if how == "mean" else total


def gin_layer(
    X: np.ndarray, A: np.ndarray, W1: np.ndarray, W2: np.ndarray, eps: float = 0.0
) -> np.ndarray:
    """New features, (N, D_out), from X, (N, D), with the weights W1, (D, H),
    and W2, (H, D_out)."""
    bag = (1 + eps) * X + gather(X, A, "sum")
    return np.maximum(bag @ W1, 0) @ W2
