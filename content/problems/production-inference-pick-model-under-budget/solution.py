import math

import numpy as np


def cascade(
    sure: np.ndarray,
    small: np.ndarray,
    large: np.ndarray,
    price: tuple[float, float],
    limit: float,
) -> tuple[float, float]:
    """The mean accuracy and the mean cost if the large model is asked whenever
    the small one is less sure than limit.

    sure: (N,), the confidence of the small model.
    small, large: (N,), booleans, whether each model is right.
    """
    keep = sure >= limit
    right = np.where(keep, small, large)
    cost = np.where(keep, price[0], price[0] + price[1])
    return float(right.mean()), float(cost.mean())


def best_limit(
    sure: np.ndarray,
    small: np.ndarray,
    large: np.ndarray,
    price: tuple[float, float],
    budget: float,
) -> float | None:
    """The limit with the highest accuracy whose mean cost is within
    the budget, or None."""
    options = []
    for limit in [*np.unique(sure).tolist(), math.inf]:
        accuracy, cost = cascade(sure, small, large, price, limit)
        if cost <= budget:
            options.append((-accuracy, cost, limit))
    return min(options)[2] if options else None
