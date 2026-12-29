from collections.abc import Callable, Sequence
from fractions import Fraction


def is_distance(points: Sequence, d: Callable) -> bool:
    """Whether d follows the laws of a distance on these points."""
    ...


def size(x: int | Fraction, p: int) -> Fraction:
    """p ** -k for x = p ** k * a / b, with a and b not divisible by p."""
    ...


def digits(x: int | Fraction, p: int, n: int) -> list[int]:
    """The first n digits of x in base p, the lowest first."""
    ...
