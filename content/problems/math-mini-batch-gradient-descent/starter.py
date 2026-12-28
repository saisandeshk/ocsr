import numpy as np


def example_gradients(X: np.ndarray, y: np.ndarray, w: np.ndarray) -> np.ndarray:
    """The gradient of (x w - y)^2 for each example on its own.

    X: (N, D), y: (N,), w: (D,). Returns (N, D).
    """
    ...


def batch_error(X: np.ndarray, y: np.ndarray, w: np.ndarray, size: int) -> float:
    """How far the mean gradient of a random batch of this size typically
    is from that of all examples."""
    ...
