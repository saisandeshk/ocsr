from collections.abc import Callable
from fractions import Fraction
from math import ceil

Number = int | Fraction
Function = Callable[[Number], Number]


def bounds(f: Function, a: Number, b: Number, n: int) -> tuple[Number, Number]:
    """The sums of the lower and of the upper rectangles over n equal slices."""
    ...


def slices(f: Function, a: Number, b: Number, gap: Number) -> int:
    """The smallest number of slices for which the two sums differ by at most gap."""
    ...


def bounds_with_turns(
    f: Function, places: list[Number], n: int
) -> tuple[Number, Number]:
    """The same for a function that turns at the inner places, with n slices for each
    piece between two of them."""
    ...
