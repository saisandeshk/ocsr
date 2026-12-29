from collections.abc import Callable, Sequence
from fractions import Fraction
from itertools import product


def is_distance(points: Sequence, d: Callable) -> bool:
    """Whether d follows the laws of a distance on these points."""
    for x, y in product(points, repeat=2):
        if d(x, y) < 0 or (d(x, y) == 0) != (x == y) or d(x, y) != d(y, x):
            return False
    return all(d(x, z) <= d(x, y) + d(y, z) for x, y, z in product(points, repeat=3))


def size(x: int | Fraction, p: int) -> Fraction:
    """p ** -k for x = p ** k * a / b, with a and b not divisible by p."""
    x, result = Fraction(x), Fraction(1)
    if x == 0:
        return x
    while x.numerator % p == 0:
        x, result = x / p, result / p
    while x.denominator % p == 0:
        x, result = x * p, result * p
    return result


def digits(x: int | Fraction, p: int, n: int) -> list[int]:
    """The first n digits of x in base p, the lowest first."""
    x, result = Fraction(x), []
    for _ in range(n):
        c = x.numerator * pow(x.denominator, -1, p) % p
        result.append(c)
        x = (x - c) / p
    return result
