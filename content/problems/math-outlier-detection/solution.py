import numpy as np


def detect_outliers_zscore(x: np.ndarray, threshold: float = 3.0) -> np.ndarray:
    """A mask of the values more than threshold standard deviations away from the mean.

    x: (N,).
    """
    return np.abs(x - x.mean()) > threshold * x.std()


def detect_outliers_iqr(x: np.ndarray, k: float = 1.5) -> np.ndarray:
    """A mask of the values more than k interquartile ranges below the first or above
    the third quartile. x: (N,)."""
    low, high = np.percentile(x, [25, 75])
    reach = k * (high - low)
    return (x < low - reach) | (x > high + reach)
