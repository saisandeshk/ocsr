from collections.abc import Callable
from math import dist

Curve = Callable[[float], tuple[float, ...]]


def _points(curve: Curve, a: float, b: float, n: int) -> list[tuple[float, ...]]:
    return [curve(a + (b - a) * i / n) for i in range(n + 1)]


def _length(points: list[tuple[float, ...]]) -> float:
    return sum(map(dist, points, points[1:]))


def chords(curve: Curve, a: float, b: float, n: int) -> float:
    """The length of the straight lines between n + 1 points of the curve."""
    return _length(_points(curve, a, b, n))


def stairs(curve: Curve, a: float, b: float, n: int) -> float:
    """The length of the way through the same points, parallel to the axes."""
    points = _points(curve, a, b, n)
    return sum(abs(x - y) for p, q in zip(points, points[1:]) for x, y in zip(p, q))


def length(curve: Curve, a: float, b: float, n: int) -> float:
    """The length of the curve, from the chords for n and for 2 * n parts."""
    points = _points(curve, a, b, 2 * n)
    return (4 * _length(points) - _length(points[::2])) / 3
