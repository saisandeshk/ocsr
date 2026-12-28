import numpy as np


def one_hot(labels: np.ndarray, classes: int) -> np.ndarray:
    """A table with a 1 in the column of each label and 0 elsewhere.

    labels: (N,). Returns (N, classes).
    """
    ...


def gaps(a: np.ndarray, b: np.ndarray) -> np.ndarray:
    """The distance from each time in a to the nearest one in b.

    a: (N,). b: (M,). Returns (N,).
    """
    ...


def rescale(X: np.ndarray) -> np.ndarray:
    """Each column moved to the range from 0 to 1.

    A column with equal values becomes 0. X: (N, D).
    """
    ...
