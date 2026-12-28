import numpy as np


def last_index(times: np.ndarray, moments: np.ndarray) -> np.ndarray:
    """For each moment, (N,), the number of the last entry of times, (K,),
    that is not later, or -1."""
    return np.searchsorted(times, moments, side="right") - 1


def as_of(
    times: np.ndarray, values: np.ndarray, moments: np.ndarray, max_age: float
) -> np.ndarray:
    """The value that was known at each moment, (N,), and nan where there was none,
    or only one that is too old."""
    i = last_index(times, moments)
    known = (i >= 0) & (moments - times[i] <= max_age)
    return np.where(known, values[i], np.nan)
