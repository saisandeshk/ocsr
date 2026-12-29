from collections.abc import Callable
from fractions import Fraction
from itertools import count
from math import ceil, isqrt

Real = Callable[[int], Fraction]  # x(n) is within 2**-n of the number


def rational(q: Fraction | int) -> Real:
    """The real number q."""
    return lambda n: Fraction(q)


def root(q: Fraction | int) -> Real:
    """The square root of q >= 0."""
    a, b = Fraction(q).as_integer_ratio()
    return lambda n: Fraction(isqrt(a * 4**n // b), 2**n)


def add(x: Real, y: Real) -> Real:
    """The sum of two real numbers."""
    return lambda n: x(n + 1) + y(n + 1)


def times(x: Real, y: Real) -> Real:
    """The product of two real numbers."""

    def product(n):
        bound = abs(x(0)) + abs(y(0)) + 3
        more = n + ceil(bound).bit_length()
        return x(more) * y(more)

    return product


def less(x: Real, y: Real) -> bool:
    """Whether x < y, for two numbers that are not equal."""
    for n in count():
        gap = y(n) - x(n)
        if abs(gap) > Fraction(2, 2**n):
            return gap > 0
