from cmath import exp, pi
from collections.abc import Callable
from math import prod


def wheel(m: int) -> list[complex]:
    """The m-th roots of unity, counterclockwise, beginning with 1."""
    ...


def every(f: Callable[[complex], complex], m: int, r: int) -> complex:
    """The sum of the coefficients of a polynomial f whose power leaves the
    remainder r when divided by m."""
    ...


def subsets(n: int, m: int) -> int:
    """How many subsets of 1, ..., n have a sum that is divisible by m."""
    ...
