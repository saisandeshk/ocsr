from collections.abc import Callable
from fractions import Fraction


def opposite(read: Callable[[int], int | Fraction], n: int) -> int | Fraction:
    """A place 0 <= x < n / 2 that is as warm as the place x + n / 2."""
    half = n // 2

    def difference(i: int) -> int | Fraction:
        return read(i) - read(i + half)

    low, high = 0, half
    u = difference(0)
    if u == 0:
        return 0
    v = -u
    while high - low > 1:
        middle = (low + high) // 2
        d = difference(middle)
        if d == 0:
            return middle
        if (d > 0) == (u > 0):
            low, u = middle, d
        else:
            high, v = middle, d
    return low + Fraction(u) / (u - v)
