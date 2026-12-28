import math

import numpy as np


def log_likelihood(rate: float, days: np.ndarray, left: np.ndarray) -> float:
    """The log of how likely all this is if customers leave at this rate.

    days, left: (N,), True for those who left.
    """
    ...


def best_rate(days: np.ndarray, left: np.ndarray) -> float:
    """The rate that makes what has happened most likely. days, left: (N,)."""
    ...
