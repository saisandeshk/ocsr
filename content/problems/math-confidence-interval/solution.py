import math
from functools import lru_cache

import numpy as np


def mean_interval(values: np.ndarray, confidence: float = 0.95) -> tuple[float, float]:
    """The two ends of the interval for the mean of n independent values, shape (n,)."""
    n = len(values)
    if n < 2:
        raise ValueError("one value says nothing about the scatter")
    reach = t_reach(confidence, n - 1) * values.std(ddof=1) / math.sqrt(n)
    return float(values.mean() - reach), float(values.mean() + reach)


# Ready to use:

POINTS, WEIGHTS = np.polynomial.legendre.leggauss(200)


def t_tail(t: float, df: float) -> float:
    """How probable a t-value at least this far from 0 is, on both sides,
    with df degrees of freedom."""

    def area(start: float) -> float:
        half = (math.pi / 2 - start) / 2
        return half * float(
            np.sum(WEIGHTS * np.cos(start + half * (POINTS + 1)) ** (df - 1))
        )

    return area(math.atan(abs(t) / math.sqrt(df))) / area(0.0)


@lru_cache
def t_reach(confidence: float, df: float) -> float:
    """How far from 0 one has to go, on both sides,
    to cover this share of the t distribution."""
    low, high = 0.0, 1000.0
    for _ in range(80):
        middle = (low + high) / 2
        low, high = (
            (middle, high) if t_tail(middle, df) > 1 - confidence else (low, middle)
        )
    return (low + high) / 2
