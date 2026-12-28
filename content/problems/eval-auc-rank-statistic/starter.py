import numpy as np


def auc_rank(scores: np.ndarray, labels: np.ndarray) -> float:
    """How often a random positive example has a higher score than a random negative
    one. Equal scores count one half.

    scores: (N,). labels: (N,), 0 or 1.
    """
    ...
