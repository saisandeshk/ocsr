import numpy as np


def cross_entropy(p: np.ndarray, q: np.ndarray, base: float = 2.0) -> float:
    """The average surprise of somebody who believes in q while p is true. Both (K,)."""
    ...


def mean_price(rain: np.ndarray, forecast: np.ndarray) -> float:
    """The mean surprise in bits at the days, (N,),
    after forecasts of the probability of rain, (N,)."""
    ...
