from collections.abc import Callable
from math import factorial

import numpy as np


def shapley(
    f: Callable[[np.ndarray], float], x: np.ndarray, baseline: np.ndarray
) -> np.ndarray:
    """The share of each feature in f(x) - f(baseline), as a mean over all orders.

    x, baseline: (n,).
    """
    n = len(x)
    inside = np.arange(2**n)[:, None] >> np.arange(n) & 1 == 1
    value = np.array([f(np.where(row, x, baseline)) for row in inside], dtype=float)
    size = inside.sum(axis=1)
    weight = np.array(
        [factorial(s) * factorial(n - s - 1) / factorial(n) for s in range(n)]
    )
    shares = np.zeros(n)
    for i in range(n):
        without = np.flatnonzero(~inside[:, i])
        shares[i] = np.sum(
            weight[size[without]] * (value[without + 2**i] - value[without])
        )
    return shares
