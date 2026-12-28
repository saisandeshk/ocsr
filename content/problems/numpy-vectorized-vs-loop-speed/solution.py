import numpy as np


def moving_average(x: np.ndarray, window: int) -> np.ndarray:
    """The mean of every stretch of this many neighbors.

    x: (N,). Returns (N - window + 1,).
    """
    sums = np.concatenate(
        [[0.0], np.cumsum(x, dtype=float)]
    )  # sums[i] is the sum of the first i numbers
    return (sums[window:] - sums[:-window]) / window
