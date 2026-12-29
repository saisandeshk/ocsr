import math


def cos_sin(angle: int) -> tuple[int, int]:
    """Cosine and sine of an angle in radians, all as multiples of 1 / ONE."""
    x, y = START, 0
    for i, theta in enumerate(ANGLES):
        if angle >= 0:
            x, y, angle = x - (y >> i), y + (x >> i), angle - theta
        else:
            x, y, angle = x + (y >> i), y - (x >> i), angle + theta
    return x, y


def angle_of(x: int, y: int) -> int:
    """The angle of the arrow (x, y) with x > 0, as a multiple of 1 / ONE."""
    total = 0
    for i, theta in enumerate(ANGLES):
        if y >= 0:
            x, y, total = x + (y >> i), y - (x >> i), total + theta
        else:
            x, y, total = x - (y >> i), y + (x >> i), total - theta
    return total


# Ready to use:

BITS = 40
ONE = 1 << BITS
ANGLES = [round(math.atan(2.0**-i) * ONE) for i in range(BITS + 1)]
START = round(ONE / math.prod(math.sqrt(1 + 4.0**-i) for i in range(BITS + 1)))
