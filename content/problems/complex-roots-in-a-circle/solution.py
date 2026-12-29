from cmath import phase, rect
from math import tau


def laps(points: list[complex]) -> int:
    """How often the closed line through the points goes around 0, counterclockwise."""
    steps = zip(points, points[1:] + points[:1])
    return round(sum(phase(after / before) for before, after in steps) / tau)


def roots_inside(coefficients: list[complex], center: complex, radius: float) -> int:
    """How many roots of c0 + c1 * z + ... + cn * z**n lie inside the circle."""
    n, values = 4096, []
    for k in range(n):
        z, value = center + rect(radius, tau * k / n), 0
        for c in reversed(coefficients):
            value = value * z + c
        values.append(value)
    return laps(values)


def radius_for_all(coefficients: list[complex]) -> float:
    """The radius of a circle around 0 that contains all roots."""
    *lower, last = coefficients
    return 1 + max((abs(c / last) for c in lower), default=0)
