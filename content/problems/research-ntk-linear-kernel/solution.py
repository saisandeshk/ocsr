import numpy as np


def linear_kernel(X1: np.ndarray, X2: np.ndarray) -> np.ndarray:
    """The dot products of all rows of X1, (M, D), with all rows of X2, (N, D).

    Returns (M, N).
    """
    return X1 @ X2.T


def train(
    K: np.ndarray, y: np.ndarray, K_new: np.ndarray, rate: float, steps: int
) -> np.ndarray:
    """The answers for new examples, (M,), after gradient descent on the training
    examples from weights 0.
    K: (N, N), y: (N,), K_new: (M, N)."""
    a = np.zeros(len(y))
    for _ in range(steps):
        a = a - rate * (K @ a - y)
    return K_new @ a
