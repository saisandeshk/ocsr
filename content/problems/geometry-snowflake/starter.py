from math import dist, log, sqrt

Point = tuple[float, float]


def refine(corners: list[Point]) -> list[Point]:
    """One step: every side gets a bump outward on its middle third.

    corners: in counterclockwise order.
    """
    ...


def length(corners: list[Point]) -> float:
    """The length of the line around the shape."""
    ...


def area(corners: list[Point]) -> float:
    """The area inside, for corners in counterclockwise order."""
    ...


def dimension(pieces: int, scale: float) -> float:
    """The dimension of a shape made of so many copies, each scale times smaller."""
    ...
