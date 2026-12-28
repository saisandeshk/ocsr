import numpy as np


def linear_kernel(X1: np.ndarray, X2: np.ndarray) -> np.ndarray:
    """The dot products of all rows of X1, (M, D), with all rows of X2, (N, D).

    Returns (M, N).
    """
    ...


def train(
    K: np.ndarray, y: np.ndarray, K_new: np.ndarray, rate: float, steps: int
) -> np.ndarray:
    """The answers for new examples, (M,), after gradient descent on the training
    examples from weights 0.
    K: (N, N), y: (N,), K_new: (M, N)."""
    ...
