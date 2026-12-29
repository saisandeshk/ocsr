from fractions import Fraction
from math import log


def ahead(k: int, b: int | Fraction, n: int) -> bool:
    """Whether n**k >= b**n, decided with whole numbers."""
    b = Fraction(b)
    return n**k * b.denominator**n >= b.numerator**n


def last_lead(k: int, b: int | Fraction) -> int:
    """The largest n >= 1 with n**k >= b**n, or 0 if there is none."""
    top = int(k / log(b))
    low = next((n for n in (top + 1, top) if n >= 1 and ahead(k, b, n)), 0)
    if low == 0:
        return 0
    step = 1
    while ahead(k, b, low + step):
        low += step
        step *= 2
    high = low + step
    while high - low > 1:
        middle = (low + high) // 2
        if ahead(k, b, middle):
            low = middle
        else:
            high = middle
    return low
