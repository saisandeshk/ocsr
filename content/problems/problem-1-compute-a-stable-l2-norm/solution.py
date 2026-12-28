import numpy as np


def length(x: np.ndarray) -> float:
    """The Euclidean length of x, (N,), whatever the size of its entries."""
    largest = float(np.abs(x).max())
    if largest == 0:
        return 0.0
    return largest * float(np.sqrt(((x / largest) ** 2).sum()))


def direction(x: np.ndarray) -> np.ndarray:
    """The vector of length 1 that points the same way as x, (N,). Zeros for zeros."""
    largest = float(np.abs(x).max())
    if largest == 0:
        return np.zeros(len(x))
    return x / largest / length(x / largest)
