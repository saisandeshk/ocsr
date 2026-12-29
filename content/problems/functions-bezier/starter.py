from math import dist

Point = tuple[float, float]


def split(control: list[Point], t: float) -> tuple[list[Point], list[Point]]:
    """The control points of the parts before and after the time t."""
    ...


def point(control: list[Point], t: float) -> Point:
    """The point of the curve at the time t."""
    ...


def polyline(control: list[Point], tolerance: float) -> list[Point]:
    """Points on the curve; straight lines between them are close enough to it."""
    ...
