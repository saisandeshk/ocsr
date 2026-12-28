import numpy as np


def count_pairs(a: np.ndarray, b: np.ndarray) -> np.ndarray:
    """How often each pair of values occurs.

    Rows: the sorted values of a. Columns: those of b. a, b: (N,).
    """
    ...


def cramers_v(a: np.ndarray, b: np.ndarray) -> float:
    """From 0, if the columns are independent, to 1,
    if one of them gives the other away."""
    ...
