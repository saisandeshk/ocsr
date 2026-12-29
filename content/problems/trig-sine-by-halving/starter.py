from math import sqrt

Point = tuple[float, float]


def add(p: Point, q: Point) -> Point:
    """The point on the circle for the sum of the angles of p and q."""
    ...


def halve(p: Point) -> Point:
    """The point for half of the angle, which is at most half a turn."""
    ...


def point(turn: float) -> Point:
    """The point (cosine, sine) for an angle, given as a fraction of a full turn."""
    ...
