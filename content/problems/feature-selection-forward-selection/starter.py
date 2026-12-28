import itertools

import numpy as np


def r_squared(X: np.ndarray, y: np.ndarray) -> float:
    """The share of the variance of y, (N,), that the best linear fit with a constant
    explains. X: (N, D)."""
    ...


def forward_selection(X: np.ndarray, y: np.ndarray, k: int) -> list[int]:
    """The numbers of k columns, each chosen as the best addition to those before it."""
    ...


def best_subset(X: np.ndarray, y: np.ndarray, k: int) -> list[int]:
    """The best of all sets of k columns, ascending."""
    ...
