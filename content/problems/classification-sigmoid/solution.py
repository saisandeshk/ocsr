import numpy as np


def sigmoid(z: np.ndarray) -> np.ndarray:
    """1 / (1 + e^-z) for each score, whatever its size.

    z: any shape. Returns the same shape.
    """
    t = np.exp(-np.abs(z))  # never above 1
    return np.where(z >= 0, 1, t) / (1 + t)
