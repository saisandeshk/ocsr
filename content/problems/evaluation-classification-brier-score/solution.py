import numpy as np


def brier_score(y_true: np.ndarray, y_prob: np.ndarray) -> float:
    """The mean squared distance between the predicted probability of a 1
    and what happened.

    y_true: (N,), 0 or 1. y_prob: (N,), between 0 and 1.
    """
    y, p = np.asarray(y_true), np.asarray(y_prob)
    if y.shape != p.shape or not y.size:
        raise ValueError(f"There are {y.size} labels and {p.size} probabilities.")
    if not np.isin(y, (0, 1)).all():
        raise ValueError("The labels must be 0 or 1.")
    if not ((p >= 0) & (p <= 1)).all():
        raise ValueError("The probabilities must lie between 0 and 1.")
    return float(np.mean((p - y) ** 2))
