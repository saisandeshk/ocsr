import numpy as np


def squeeze(x: np.ndarray) -> np.ndarray:
    """The mean of each map of x, (C, H, W): (C,)."""
    ...


def excite(s: np.ndarray, W1: np.ndarray, W2: np.ndarray) -> np.ndarray:
    """A volume between 0 and 1 for each map, (C,), from their means s, (C,).

    W1: (C / r, C), W2: (C, C / r).
    """
    ...


def recalibrate(x: np.ndarray, W1: np.ndarray, W2: np.ndarray) -> np.ndarray:
    """The maps x, (C, H, W), each multiplied by its volume."""
    ...
