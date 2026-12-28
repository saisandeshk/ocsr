import numpy as np


def slope(A: np.ndarray, b: np.ndarray, x: np.ndarray) -> np.ndarray:
    """The gradient of x^T A x / 2 + b^T x at x.

    A: (N, N), b and x: (N,). Returns (N,).
    """
    ...


def lowest(A: np.ndarray, b: np.ndarray) -> np.ndarray:
    """The x, (N,), for which x^T A x / 2 + b^T x is smallest."""
    ...
