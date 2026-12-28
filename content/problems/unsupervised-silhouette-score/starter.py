import numpy as np


def silhouette_score(X: np.ndarray, labels: np.ndarray) -> float:
    """How much nearer the points are to their own group than to the next one,
    on average, from -1 to 1.

    X: (N, D). labels: (N,), the group of each point.
    """
    ...
