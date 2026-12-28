import numpy as np


def moving_average(x: np.ndarray, window: int) -> np.ndarray:
    """The mean of every stretch of this many neighbors.

    x: (N,). Returns (N - window + 1,).
    """
    ...
