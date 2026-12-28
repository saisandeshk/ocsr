from itertools import combinations_with_replacement

import numpy as np


def products(D: int, degree: int) -> list[tuple[int, ...]]:
    """All products of D features with up to this many factors,
    each as a tuple of feature numbers."""
    ...


def expand(X: np.ndarray, degree: int) -> np.ndarray:
    """A column for each product of the columns of X, (N, D). Returns (N, K)."""
    ...
