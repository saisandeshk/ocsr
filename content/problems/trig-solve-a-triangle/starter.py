from math import acos, cos, degrees, radians, sqrt


def third_side(a: float, b: float, gamma: float) -> float:
    """The side opposite to the angle gamma (in degrees) between the sides a and b."""
    ...


def angles(a: float, b: float, c: float) -> tuple[float, float, float]:
    """The angles opposite to the sides a, b and c, in degrees."""
    ...


def third_sides(a: float, b: float, alpha: float) -> list[float]:
    """All lengths of the third side, if alpha (in degrees) is opposite to a."""
    ...
