from fractions import Fraction
from math import log2


def orbit(x: float, steps: int) -> float:
    """The value after so many steps of x -> 4 * x * (1 - x), with floats."""
    for _ in range(steps):
        x = 4 * x * (1 - x)
    return x


def forecast(x: Fraction, steps: int) -> float:
    """The same from an exact start, with so many digits that the result is right."""
    bits = 2 * steps + 60
    one = 1 << bits
    value = x.numerator * one // x.denominator
    for _ in range(steps):
        value = 4 * value * (one - value) >> bits
    return value / one


def bits_lost(r: float, x: float, steps: int) -> float:
    """How many bits a step of x -> r * x * (1 - x) loses, on average."""
    total = 0.0
    for _ in range(steps):
        total += log2(abs(r * (1 - 2 * x)))
        x = r * x * (1 - x)
    return total / steps
