from collections.abc import Callable
from fractions import Fraction
from math import ceil

Number = int | Fraction
Function = Callable[[Number], Number]


def bounds(f: Function, a: Number, b: Number, n: int) -> tuple[Number, Number]:
    """The sums of the lower and of the upper rectangles over n equal slices."""
    h = Fraction(b - a) / n
    inner = sum(f(a + i * h) for i in range(1, n))
    ends = f(a), f(b)
    return h * (inner + min(ends)), h * (inner + max(ends))


def slices(f: Function, a: Number, b: Number, gap: Number) -> int:
    """The smallest number of slices for which the two sums differ by at most gap."""
    return max(1, ceil(Fraction(b - a) * abs(f(b) - f(a)) / gap))


def bounds_with_turns(
    f: Function, places: list[Number], n: int
) -> tuple[Number, Number]:
    """The same for a function that turns at the inner places, with n slices for each
    piece between two of them."""
    pieces = [bounds(f, a, b, n) for a, b in zip(places, places[1:])]
    return sum(low for low, _ in pieces), sum(high for _, high in pieces)
