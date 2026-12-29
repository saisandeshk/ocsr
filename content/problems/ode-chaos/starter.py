from fractions import Fraction
from math import log2


def orbit(x: float, steps: int) -> float:
    """The value after so many steps of x -> 4 * x * (1 - x), with floats."""
    ...


def forecast(x: Fraction, steps: int) -> float:
    """The same from an exact start, with so many digits that the result is right."""
    ...


def bits_lost(r: float, x: float, steps: int) -> float:
    """How many bits a step of x -> r * x * (1 - x) loses, on average."""
    ...
