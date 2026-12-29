import struct
from fractions import Fraction


def exact(bits: int) -> Fraction:
    """The stored value of 64 bits."""
    ...


def nearest(x: Fraction) -> int:
    """The bits of the stored number that is closest to x, the even one of two."""
    ...


def add(a: int, b: int) -> int:
    """The bits of the sum, as a processor has to deliver them."""
    ...


# Ready to use:


def bits_of(x: float) -> int:
    """The 64 bits of a float, as a whole number."""
    return struct.unpack(">Q", struct.pack(">d", x))[0]


def float_of(bits: int) -> float:
    """The float with these 64 bits."""
    return struct.unpack(">d", struct.pack(">Q", bits))[0]
