import math

import numpy as np


def welch_test(a: np.ndarray, b: np.ndarray) -> tuple[float, float, float]:
    """The t-value, the degrees of freedom and the two-sided p-value for the means
    of two groups."""
    e_a, e_b = a.var(ddof=1) / len(a), b.var(ddof=1) / len(b)
    if e_a + e_b == 0:
        raise ValueError("neither group scatters")
    t = float((a.mean() - b.mean()) / math.sqrt(e_a + e_b))
    df = float((e_a + e_b) ** 2 / (e_a**2 / (len(a) - 1) + e_b**2 / (len(b) - 1)))
    return t, df, t_tail(t, df)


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
