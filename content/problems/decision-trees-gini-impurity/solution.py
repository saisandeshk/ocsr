import numpy as np


def gini_impurity(labels: np.ndarray) -> float:
    """The probability that two random members of the group have different labels.

    labels: (N,), N may be 0.
    """
    if len(labels) == 0:
        return 0.0
    _, counts = np.unique(labels, return_counts=True)
    shares = counts / len(labels)
    return float(1 - (shares**2).sum())
