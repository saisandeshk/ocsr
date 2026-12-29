from math import acos, cos, degrees, radians, sqrt


def third_side(a: float, b: float, gamma: float) -> float:
    """The side opposite to the angle gamma (in degrees) between the sides a and b."""
    return sqrt(a * a + b * b - 2 * a * b * cos(radians(gamma)))


def angles(a: float, b: float, c: float) -> tuple[float, float, float]:
    """The angles opposite to the sides a, b and c, in degrees."""

    def opposite(x: float, y: float, z: float) -> float:
        return degrees(acos((y * y + z * z - x * x) / (2 * y * z)))

    return opposite(a, b, c), opposite(b, c, a), opposite(c, a, b)


def third_sides(a: float, b: float, alpha: float) -> list[float]:
    """All lengths of the third side, if alpha (in degrees) is opposite to a."""
    middle = b * cos(radians(alpha))
    square = middle * middle - (b - a) * (b + a)
    if square < 0:
        return []
    return [c for c in (middle - sqrt(square), middle + sqrt(square)) if c > 0]
