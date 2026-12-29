import math
from fractions import Fraction


def decode(pattern: int, k: int, n: int) -> Fraction | float:
    """The exact value of a pattern with k bits of exponent and n bits of fraction,
    or math.inf, -math.inf or math.nan."""
    sign = -1 if pattern >> k + n else 1
    E, F = pattern >> n & (1 << k) - 1, pattern & (1 << n) - 1
    if E == (1 << k) - 1:
        return math.nan if F else sign * math.inf
    bias = (1 << k - 1) - 1
    digits = F if E == 0 else F + (1 << n)
    return sign * digits * Fraction(2) ** (max(E, 1) - bias - n)


def encode(value: Fraction, k: int, n: int) -> int:
    """The pattern of the nearest number, and of two equally near ones the even one."""
    sign = 1 << k + n if value < 0 else 0
    size = abs(Fraction(value))
    if size == 0:
        return 0
    e = size.numerator.bit_length() - size.denominator.bit_length()
    if Fraction(2) ** e > size:
        e -= 1
    bias = (1 << k - 1) - 1
    e = max(e, 1 - bias)
    steps = round(size / Fraction(2) ** (e - n))
    infinity = (1 << k) - 1 << n
    # A carry out of the fraction runs into the exponent, where it belongs.
    return sign | min((e + bias - 1 << n) + steps, infinity)
