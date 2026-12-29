import math
from fractions import Fraction


def decode(pattern: int, k: int, n: int) -> Fraction | float:
    """The exact value of a pattern with k bits of exponent and n bits of fraction,
    or math.inf, -math.inf or math.nan."""
    ...


def encode(value: Fraction, k: int, n: int) -> int:
    """The pattern of the nearest number, and of two equally near ones the even one."""
    ...
