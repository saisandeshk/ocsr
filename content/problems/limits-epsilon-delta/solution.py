from fractions import Fraction
from math import ceil, pi

Number = int | Fraction


def shift(coefficients: list[Number], a: Number) -> list[Number]:
    """The coefficients of f(a + h) as a polynomial in h."""
    result = []
    for c in reversed(coefficients):
        # result * (a + h) + c
        result = [a * p + q for p, q in zip([*result, 0], [0, *result])]
        result[0] += c
    return result


def delta(coefficients: list[Number], a: Number, epsilon: Number) -> Number:
    """A distance such that f(x) is within epsilon of f(a) for all x that close to a."""
    total = sum(abs(b) for b in shift(coefficients, a)[1:])
    return min(1, Fraction(epsilon) / total) if total else 1


def refute(limit: float, delta: float) -> float:
    """An x with 0 < x <= delta where sin(1 / x) is at least 1/2 away from limit."""
    k = ceil(1 / delta) + 1
    quarter = pi / 2 if limit <= 0 else 3 * pi / 2
    return 1 / (quarter + 2 * pi * k)
