from fractions import Fraction

Line = tuple[int, int, int]


def count_solutions(first: Line, second: Line) -> float:
    """How many points lie on both lines a x + b y = c: 1, 0 or math.inf."""
    ...


def meet(first: Line, second: Line) -> tuple[Fraction, Fraction]:
    """The one point (x, y) on both lines.

    A ValueError if there is none, or more than one.
    """
    ...
