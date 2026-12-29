from math import dist, sqrt

Point = tuple[float, float]


def line_line(a: Point, b: Point, c: Point, d: Point) -> Point | None:
    """The point in which the lines through a, b and through c, d meet."""
    ...


def line_circle(a: Point, b: Point, center: Point, through: Point) -> list[Point]:
    """The points in which the line through a and b meets the circle around center
    through another point, in the direction from a to b."""
    ...


def circle_circle(
    center1: Point, through1: Point, center2: Point, through2: Point
) -> list[Point]:
    """The points in which two circles meet, the one to the left of the way from
    center1 to center2 first."""
    ...


def midpoint(a: Point, b: Point) -> Point:
    """The middle between two points."""
    ...


def pentagon(center: Point, corner: Point) -> list[Point]:
    """The corners of the regular pentagon, from this one on counterclockwise."""
    ...
