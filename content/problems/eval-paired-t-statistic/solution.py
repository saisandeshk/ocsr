import numpy as np


def paired_t_statistic(a: np.ndarray, b: np.ndarray) -> float:
    """The mean of the differences a - b, in units of its standard error.

    a, b: (n,), scores on the same folds.
    """
    return _t(np.mean(_same(a, b)), np.var(a - b, ddof=1) / len(a))


def apart_t_statistic(a: np.ndarray, b: np.ndarray) -> float:
    """The difference of the two means, in units of its standard error,
    as if a and b came from different folds."""
    return _t(np.mean(_same(a, b)), (np.var(a, ddof=1) + np.var(b, ddof=1)) / len(a))


def _same(a: np.ndarray, b: np.ndarray) -> np.ndarray:
    if len(a) != len(b) or len(a) < 2:
        raise ValueError("a and b need the same length, and at least two scores")
    return a - b


def _t(difference: float, squared_error: float) -> float:
    if squared_error == 0:
        raise ValueError("nothing scatters")
    return float(difference / np.sqrt(squared_error))
