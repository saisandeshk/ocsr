import math
from fractions import Fraction

Line = tuple[int, int, int]


def count_solutions(first: Line, second: Line) -> float:
    """How many points lie on both lines a x + b y = c: 1, 0 or math.inf."""
    (a1, b1, c1), (a2, b2, c2) = first, second
    if a1 * b2 != a2 * b1:
        return 1
    return math.inf if c1 * b2 == c2 * b1 and a1 * c2 == a2 * c1 else 0


def meet(first: Line, second: Line) -> tuple[Fraction, Fraction]:
    """The one point (x, y) on both lines.

    A ValueError if there is none, or more than one.
    """
    if count_solutions(first, second) != 1:
        raise ValueError("the lines do not meet in exactly one point")
    (a1, b1, c1), (a2, b2, c2) = first, second
    determinant = a1 * b2 - a2 * b1
    return Fraction(c1 * b2 - c2 * b1, determinant), Fraction(
        a1 * c2 - a2 * c1, determinant
    )
