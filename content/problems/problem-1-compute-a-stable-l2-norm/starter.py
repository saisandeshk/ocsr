import numpy as np


def length(x: np.ndarray) -> float:
    """The Euclidean length of x, (N,), whatever the size of its entries."""
    ...


def direction(x: np.ndarray) -> np.ndarray:
    """The vector of length 1 that points the same way as x, (N,). Zeros for zeros."""
    ...
