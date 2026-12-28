import numpy as np


def split_error(y: np.ndarray, p: np.ndarray) -> tuple[float, float, float]:
    """(shift, stretch, scatter), which add up to the mean squared error
    of the predictions p. Both (N,)."""
    ...


def explained_variance(y: np.ndarray, p: np.ndarray) -> float:
    """1 for errors that are all the same, 0 for predictions that say nothing."""
    ...
