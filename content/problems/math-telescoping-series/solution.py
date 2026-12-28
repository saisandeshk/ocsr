from collections.abc import Callable
from fractions import Fraction


def telescoped(b: Callable[[int], Fraction], lag: int, n: int) -> Fraction:
    """The sum of b(k) - b(k + lag) for k = 1, ..., n,
    with at most 2 * lag calls of b."""
    first = sum(b(k) for k in range(1, lag + 1))
    last = sum(b(n + k) for k in range(1, lag + 1))
    return first - last


def gap_sum(n: int, lag: int) -> Fraction:
    """The sum of 1 / (k * (k + lag)) for k = 1, ..., n, exact."""
    return Fraction(telescoped(lambda k: Fraction(1, k), lag, n)) / lag
