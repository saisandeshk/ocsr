import numpy as np


def average_precision(y_true: np.ndarray, scores: np.ndarray) -> float:
    """The mean of the precision at each positive example, from the highest score down.

    y_true: (N,), 0 or 1. scores: (N,).
    """
    ...
