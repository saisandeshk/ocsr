import itertools
import math

import numpy as np


def mean_ranks(scores: np.ndarray) -> np.ndarray:
    """The mean rank of each method, (k,), with 1 for the best.

    scores: (N, k), higher is better.
    """
    ...


def friedman(scores: np.ndarray) -> float:
    """How far the mean ranks are from being equal. scores: (N, k)."""
    ...


def different_pairs(scores: np.ndarray) -> list[tuple[int, int]]:
    """The pairs of methods whose mean ranks differ by at least
    the critical difference."""
    ...


# Ready to use:

LIMIT = {
    2: 3.84,
    3: 5.99,
    4: 7.81,
    5: 9.49,
    6: 11.07,
    7: 12.59,
    8: 14.07,
    9: 15.51,
    10: 16.92,
}
Q = {
    2: 1.960,
    3: 2.343,
    4: 2.569,
    5: 2.728,
    6: 2.850,
    7: 2.949,
    8: 3.031,
    9: 3.102,
    10: 3.164,
}
