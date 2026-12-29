from fractions import Fraction

Number = int | Fraction
Line = tuple[Number, Number]


def compose(f: Line, g: Line) -> Line:
    """The function "first g, then f". A pair (a, b) stands for x -> a * x + b."""
    ...


def repeat(f: Line, n: int) -> Line:
    """The function f, applied n times."""
    ...


def payment(debt: Number, rate: Number, months: int) -> Number:
    """What to pay each month so that the debt is 0 in the end."""
    ...
