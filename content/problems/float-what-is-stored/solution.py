import struct
from fractions import Fraction


def exact(bits: int) -> Fraction:
    """The stored value of 64 bits."""
    if bits == 0:
        return Fraction(0)
    sign, exponent, m = bits >> 63, bits >> 52 & 2047, bits & (2**52 - 1)
    return (-1) ** sign * (2**52 + m) * Fraction(2) ** (exponent - 1075)


def nearest(x: Fraction) -> int:
    """The bits of the stored number that is closest to x, the even one of two."""
    if x == 0:
        return 0
    sign, x = int(x < 0), abs(x)
    e = x.numerator.bit_length() - x.denominator.bit_length() - 52
    if x / Fraction(2) ** e < 2**52:
        e -= 1
    scaled = x / Fraction(2) ** e
    whole, rest = divmod(scaled.numerator, scaled.denominator)
    if 2 * rest > scaled.denominator or (2 * rest == scaled.denominator and whole % 2):
        whole += 1
    return (sign << 63) + (e + 1075 << 52) + whole - 2**52


def add(a: int, b: int) -> int:
    """The bits of the sum, as a processor has to deliver them."""
    return nearest(exact(a) + exact(b))


# Ready to use:


def bits_of(x: float) -> int:
    """The 64 bits of a float, as a whole number."""
    return struct.unpack(">Q", struct.pack(">d", x))[0]


def float_of(bits: int) -> float:
    """The float with these 64 bits."""
    return struct.unpack(">d", struct.pack(">Q", bits))[0]
