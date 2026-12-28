import numpy as np


def brier_score(y_true: np.ndarray, y_prob: np.ndarray) -> float:
    """The mean squared distance between the predicted probability of a 1
    and what happened.

    y_true: (N,), 0 or 1. y_prob: (N,), between 0 and 1.
    """
    ...
