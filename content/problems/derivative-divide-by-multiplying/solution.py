from collections.abc import Callable
from fractions import Fraction

Number = float | Fraction


def newton(f: Callable, slope: Callable, x: Number, steps: int) -> list[Number]:
    """The points of Newton's method from x on."""
    points = [x]
    for _ in range(steps):
        x = x - f(x) / slope(x)
        points.append(x)
    return points


def reciprocal(a: Number, x: Number, steps: int) -> list[Number]:
    """The points of Newton's method for 1 / a, without a division."""
    points = [x]
    for _ in range(steps):
        x = x * (2 - a * x)
        points.append(x)
    return points


def quotient(n: int, d: int) -> int:
    """The whole part of n / d, without a division."""
    k = n.bit_length() + 1
    one = 1 << k
    if d >= one:
        return 0
    # x is about one / d. The start is more than half of it.
    x = one >> d.bit_length()
    for _ in range(k.bit_length() + 1):
        x = x * (2 * one - d * x) >> k
    q = n * x >> k
    while n - q * d < 0:
        q -= 1
    while n - q * d >= d:
        q += 1
    return q
