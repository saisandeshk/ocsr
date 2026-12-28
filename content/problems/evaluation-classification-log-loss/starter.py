import numpy as np


def log_loss(y: np.ndarray, p: np.ndarray, eps: float = 1e-15) -> float:
    """The mean of -ln(probability that was given to what happened).

    y: (N,), 0 or 1. p: (N,), for class 1.
    """
    ...


def skill(y: np.ndarray, p: np.ndarray) -> float:
    """1 for a perfect forecast, 0 for one that is as good as always saying
    the share of positives."""
    ...
