from collections.abc import Callable
from fractions import Fraction


def opposite(read: Callable[[int], int | Fraction], n: int) -> int | Fraction:
    """A place 0 <= x < n / 2 that is as warm as the place x + n / 2."""
    ...
