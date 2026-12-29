from fractions import Fraction
from math import gcd

Point = tuple[int, int]


def area(corners: list[Point]) -> Fraction:
    """The area of a polygon with these corners, in the order of a walk around it."""
    ...


def on_edge(corners: list[Point]) -> int:
    """How many points with whole coordinates lie on the edge."""
    ...


def inside(corners: list[Point]) -> int:
    """How many points with whole coordinates lie inside, but not on the edge."""
    ...
