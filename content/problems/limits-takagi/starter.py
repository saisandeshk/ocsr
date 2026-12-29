from fractions import Fraction

Number = int | Fraction


def takagi(x: Number) -> Number:
    """The sum of s(2**k * x) / 2**k over all k, where s is the distance from the
    nearest whole number."""
    ...


def slope(x: Number, n: int) -> Number:
    """The slope of the line over the interval of width 1 / 2**n that contains x."""
    ...


def tolerance(epsilon: Number) -> Number:
    """How close x and y must be so that takagi(x), takagi(y) differ by <= epsilon."""
    ...
