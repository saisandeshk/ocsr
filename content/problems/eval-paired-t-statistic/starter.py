import numpy as np


def paired_t_statistic(a: np.ndarray, b: np.ndarray) -> float:
    """The mean of the differences a - b, in units of its standard error.

    a, b: (n,), scores on the same folds.
    """
    ...


def apart_t_statistic(a: np.ndarray, b: np.ndarray) -> float:
    """The difference of the two means, in units of its standard error,
    as if a and b came from different folds."""
    ...
