import math
from collections.abc import Callable


def pass_at_k(n: int, c: int, k: int) -> float:
    """The probability that k attempts, picked from n of which c passed,
    contain at least one that passed."""
    return 1 - math.comb(n - c, k) / math.comb(n, k)


def average(
    estimate: Callable[[int, int, int], float], p: float, n: int, k: int
) -> float:
    """The mean of estimate(n, c, k) over all experiments with n attempts that are right
    with the probability p."""
    return math.fsum(chance(c, n, p) * estimate(n, c, k) for c in range(n + 1))


def chance(c: int, n: int, p: float) -> float:
    """The probability of c right attempts among n."""
    if p in (0, 1):
        return float(c == n * p)
    ways = math.lgamma(n + 1) - math.lgamma(c + 1) - math.lgamma(n - c + 1)
    return math.exp(ways + c * math.log(p) + (n - c) * math.log1p(-p))
