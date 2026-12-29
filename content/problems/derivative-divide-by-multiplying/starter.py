from collections.abc import Callable
from fractions import Fraction

Number = float | Fraction


def newton(f: Callable, slope: Callable, x: Number, steps: int) -> list[Number]:
    """The points of Newton's method from x on."""
    ...


def reciprocal(a: Number, x: Number, steps: int) -> list[Number]:
    """The points of Newton's method for 1 / a, without a division."""
    ...


def quotient(n: int, d: int) -> int:
    """The whole part of n / d, without a division."""
    ...
