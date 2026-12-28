import math

import numpy as np


def size(A: np.ndarray) -> float:
    """The largest sum of absolute values in a row."""
    return float(np.abs(A).sum(axis=1).max())


def condition_number(A: np.ndarray) -> float:
    """The size of A times the size of its inverse.

    A: (N, N). math.inf if there is no inverse.
    """
    try:
        return size(A) * size(np.linalg.inv(A))
    except np.linalg.LinAlgError:
        return math.inf


def digits_left(A: np.ndarray, digits: float) -> float:
    """How many digits of the solution of A x = b can be trusted if b has this many.

    At least 0.
    """
    return max(0.0, digits - math.log10(condition_number(A)))
