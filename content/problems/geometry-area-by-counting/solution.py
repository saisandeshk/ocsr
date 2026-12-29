from fractions import Fraction
from math import gcd

Point = tuple[int, int]


def _sides(corners: list[Point]) -> zip:
    return zip(corners, corners[1:] + corners[:1])


def area(corners: list[Point]) -> Fraction:
    """The area of a polygon with these corners, in the order of a walk around it."""
    twice = sum(px * qy - qx * py for (px, py), (qx, qy) in _sides(corners))
    return Fraction(abs(twice), 2)


def on_edge(corners: list[Point]) -> int:
    """How many points with whole coordinates lie on the edge."""
    return sum(gcd(qx - px, qy - py) for (px, py), (qx, qy) in _sides(corners))


def inside(corners: list[Point]) -> int:
    """How many points with whole coordinates lie inside, but not on the edge."""
    return int(area(corners) - Fraction(on_edge(corners), 2) + 1)
