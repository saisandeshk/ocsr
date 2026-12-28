import numpy as np


def places(scores: np.ndarray) -> np.ndarray:
    """The place of each score, (N,): 1 for the highest,
    and equal ones share the better place."""
    ...


def mean_ranks(x: np.ndarray) -> np.ndarray:
    """The rank of each value, (N,): 1 for the smallest,
    and equal ones share the mean of their ranks."""
    ...


def spearman(x: np.ndarray, y: np.ndarray) -> float:
    """How far x and y, (N,), rise together: the correlation of their ranks."""
    ...
