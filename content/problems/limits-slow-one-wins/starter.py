from fractions import Fraction
from math import log


def ahead(k: int, b: int | Fraction, n: int) -> bool:
    """Whether n**k >= b**n, decided with whole numbers."""
    ...


def last_lead(k: int, b: int | Fraction) -> int:
    """The largest n >= 1 with n**k >= b**n, or 0 if there is none."""
    ...
