import itertools
import math

import numpy as np


def mean_ranks(scores: np.ndarray) -> np.ndarray:
    """The mean rank of each method, (k,), with 1 for the best.

    scores: (N, k), higher is better.
    """
    others, own = scores[:, None, :], scores[:, :, None]
    ranks = (others > own).sum(axis=2) + ((others == own).sum(axis=2) + 1) / 2
    return ranks.mean(axis=0)


def friedman(scores: np.ndarray) -> float:
    """How far the mean ranks are from being equal. scores: (N, k)."""
    N, k = scores.shape
    apart = mean_ranks(scores) - (k + 1) / 2
    return float(12 * N / (k * (k + 1)) * (apart**2).sum())


def different_pairs(scores: np.ndarray) -> list[tuple[int, int]]:
    """The pairs of methods whose mean ranks differ by at least
    the critical difference."""
    N, k = scores.shape
    if friedman(scores) <= LIMIT[k]:
        return []
    ranks, critical = mean_ranks(scores), Q[k] * math.sqrt(k * (k + 1) / (6 * N))
    return [
        (i, j)
        for i, j in itertools.combinations(range(k), 2)
        if abs(ranks[i] - ranks[j]) >= critical - 1e-9
    ]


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
