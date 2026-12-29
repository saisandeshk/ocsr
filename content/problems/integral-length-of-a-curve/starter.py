from collections.abc import Callable
from math import dist

Curve = Callable[[float], tuple[float, ...]]


def chords(curve: Curve, a: float, b: float, n: int) -> float:
    """The length of the straight lines between n + 1 points of the curve."""
    ...


def stairs(curve: Curve, a: float, b: float, n: int) -> float:
    """The length of the way through the same points, parallel to the axes."""
    ...


def length(curve: Curve, a: float, b: float, n: int) -> float:
    """The length of the curve, from the chords for n and for 2 * n parts."""
    ...
