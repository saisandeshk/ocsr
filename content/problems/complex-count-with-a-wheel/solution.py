from cmath import exp, pi
from collections.abc import Callable
from math import prod


def wheel(m: int) -> list[complex]:
    """The m-th roots of unity, counterclockwise, beginning with 1."""
    return [exp(2j * pi * k / m) for k in range(m)]


def every(f: Callable[[complex], complex], m: int, r: int) -> complex:
    """The sum of the coefficients of a polynomial f whose power leaves the
    remainder r when divided by m."""
    seats = wheel(m)
    return sum(f(seats[j]) * seats[-j * r % m] for j in range(m)) / m


def subsets(n: int, m: int) -> int:
    """How many subsets of 1, ..., n have a sum that is divisible by m."""
    count = every(lambda x: prod(1 + x**k for k in range(1, n + 1)), m, 0)
    return round(count.real)
