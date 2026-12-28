import numpy as np


def one_hot(labels: np.ndarray, classes: int) -> np.ndarray:
    """A table with a 1 in the column of each label and 0 elsewhere.

    labels: (N,). Returns (N, classes).
    """
    return (labels[:, None] == np.arange(classes)).astype(float)


def gaps(a: np.ndarray, b: np.ndarray) -> np.ndarray:
    """The distance from each time in a to the nearest one in b.

    a: (N,). b: (M,). Returns (N,).
    """
    return np.abs(a[:, None] - b).min(axis=1)


def rescale(X: np.ndarray) -> np.ndarray:
    """Each column moved to the range from 0 to 1.

    A column with equal values becomes 0. X: (N, D).
    """
    low = X.min(axis=0)
    width = X.max(axis=0) - low
    return (X - low) / np.where(width > 0, width, 1)
