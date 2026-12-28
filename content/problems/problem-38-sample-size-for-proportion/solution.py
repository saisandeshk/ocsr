import math
from statistics import NormalDist

NORMAL = NormalDist()


def visitors_needed(
    p0: float, p1: float, alpha: float = 0.05, power: float = 0.8
) -> int:
    """How many visitors each of the two groups needs to find a change of the rate
    from p0 to p1."""
    if p0 == p1:
        raise ValueError("no number of visitors can show an effect of 0")
    z = NORMAL.inv_cdf(1 - alpha / 2) + NORMAL.inv_cdf(power)
    variance = p0 * (1 - p0) + p1 * (1 - p1)
    return math.ceil(z**2 * variance / (p1 - p0) ** 2)


def power_of(n: int, p0: float, p1: float, alpha: float = 0.05) -> float:
    """How often a test with n visitors in each group finds a change of the rate
    from p0 to p1."""
    if p0 == p1:
        raise ValueError("there is no effect to find")
    error = math.sqrt((p0 * (1 - p0) + p1 * (1 - p1)) / n)
    return NORMAL.cdf(abs(p1 - p0) / error - NORMAL.inv_cdf(1 - alpha / 2))
