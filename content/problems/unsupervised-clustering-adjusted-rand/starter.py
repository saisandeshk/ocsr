import numpy as np


def rand_index(a: np.ndarray, b: np.ndarray) -> float:
    """The share of all pairs of points on which two clusterings, (N,) each,
    give the same answer."""
    ...


def adjusted_rand_index(a: np.ndarray, b: np.ndarray) -> float:
    """The same, so that random labels have 0 on average and equal clusterings 1."""
    ...
