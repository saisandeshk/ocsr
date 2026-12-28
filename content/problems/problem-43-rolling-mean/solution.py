import numpy as np


def past_mean(y: np.ndarray, window: int) -> np.ndarray:
    """At each place t the mean of the window values before t,
    and nan if there are fewer. y: (T,)."""
    means = np.full(len(y), np.nan)
    sums = np.concatenate([[0.0], np.cumsum(y)])
    if window < len(y):
        means[window:] = (sums[window:-1] - sums[: -window - 1]) / window
    return means
