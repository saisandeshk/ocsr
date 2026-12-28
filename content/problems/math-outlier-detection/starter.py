import numpy as np


def detect_outliers_zscore(x: np.ndarray, threshold: float = 3.0) -> np.ndarray:
    """A mask of the values more than threshold standard deviations away from the mean.

    x: (N,).
    """
    ...


def detect_outliers_iqr(x: np.ndarray, k: float = 1.5) -> np.ndarray:
    """A mask of the values more than k interquartile ranges below the first or above
    the third quartile. x: (N,)."""
    ...
