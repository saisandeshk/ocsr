import math


def roots(a: float, b: float, c: float) -> tuple[float, float]:
    """Both solutions of a x**2 + b x + c = 0, the smaller one first."""
    q = -(b + math.copysign(math.sqrt(b * b - 4 * a * c), b)) / 2
    first, second = sorted((q / a, c / q))
    return first, second


def rise(x: float) -> float:
    """1 - cos x, also for tiny x."""
    return 2 * math.sin(x / 2) ** 2


def area(a: float, b: float, c: float) -> float:
    """The area of the triangle with these sides, also for a needle."""
    c, b, a = sorted((a, b, c))
    product = (a + (b + c)) * (c - (a - b)) * (c + (a - b)) * (a + (b - c))
    return math.sqrt(product) / 4
