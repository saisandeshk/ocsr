import math
from collections.abc import Callable


def pass_at_k(n: int, c: int, k: int) -> float:
    """The probability that k attempts, picked from n of which c passed,
    contain at least one that passed."""
    ...


def average(
    estimate: Callable[[int, int, int], float], p: float, n: int, k: int
) -> float:
    """The mean of estimate(n, c, k) over all experiments with n attempts that are right
    with the probability p."""
    ...
