import numpy as np


def cross_entropy(p: np.ndarray, q: np.ndarray, base: float = 2.0) -> float:
    """The average surprise of somebody who believes in q while p is true. Both (K,)."""
    p, q = p[p > 0], q[p > 0]
    if (q == 0).any():
        return float("inf")
    return float(-np.sum(p * np.log(q)) / np.log(base))


def mean_price(rain: np.ndarray, forecast: np.ndarray) -> float:
    """The mean surprise in bits at the days, (N,),
    after forecasts of the probability of rain, (N,)."""
    given = np.where(rain, forecast, 1 - forecast)
    return cross_entropy(np.full(len(given), 1 / len(given)), given)
