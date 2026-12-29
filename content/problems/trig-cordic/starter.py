import math


def cos_sin(angle: int) -> tuple[int, int]:
    """Cosine and sine of an angle in radians, all as multiples of 1 / ONE."""
    ...


def angle_of(x: int, y: int) -> int:
    """The angle of the arrow (x, y) with x > 0, as a multiple of 1 / ONE."""
    ...


# Ready to use:

BITS = 40
ONE = 1 << BITS
ANGLES = [round(math.atan(2.0**-i) * ONE) for i in range(BITS + 1)]
START = round(ONE / math.prod(math.sqrt(1 + 4.0**-i) for i in range(BITS + 1)))
