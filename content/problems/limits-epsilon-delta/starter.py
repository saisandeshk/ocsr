from fractions import Fraction
from math import ceil, pi

Number = int | Fraction


def shift(coefficients: list[Number], a: Number) -> list[Number]:
    """The coefficients of f(a + h) as a polynomial in h."""
    ...


def delta(coefficients: list[Number], a: Number, epsilon: Number) -> Number:
    """A distance such that f(x) is within epsilon of f(a) for all x that close to a."""
    ...


def refute(limit: float, delta: float) -> float:
    """An x with 0 < x <= delta where sin(1 / x) is at least 1/2 away from limit."""
    ...
