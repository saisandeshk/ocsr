from cmath import phase, rect
from math import tau


def laps(points: list[complex]) -> int:
    """How often the closed line through the points goes around 0, counterclockwise."""
    ...


def roots_inside(coefficients: list[complex], center: complex, radius: float) -> int:
    """How many roots of c0 + c1 * z + ... + cn * z**n lie inside the circle."""
    ...


def radius_for_all(coefficients: list[complex]) -> float:
    """The radius of a circle around 0 that contains all roots."""
    ...
