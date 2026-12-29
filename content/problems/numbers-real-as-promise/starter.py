from collections.abc import Callable
from fractions import Fraction
from itertools import count
from math import ceil, isqrt

Real = Callable[[int], Fraction]  # x(n) is within 2**-n of the number


def rational(q: Fraction | int) -> Real:
    """The real number q."""
    ...


def root(q: Fraction | int) -> Real:
    """The square root of q >= 0."""
    ...


def add(x: Real, y: Real) -> Real:
    """The sum of two real numbers."""
    ...


def times(x: Real, y: Real) -> Real:
    """The product of two real numbers."""
    ...


def less(x: Real, y: Real) -> bool:
    """Whether x < y, for two numbers that are not equal."""
    ...
