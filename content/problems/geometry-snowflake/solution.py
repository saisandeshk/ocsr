from math import dist, log, sqrt

Point = tuple[float, float]


def refine(corners: list[Point]) -> list[Point]:
    """One step: every side gets a bump outward on its middle third.

    corners: in counterclockwise order.
    """
    c, s = 0.5, -sqrt(3) / 2  # cosine and sine of 60 degrees to the right
    new = []
    for (px, py), (qx, qy) in _sides(corners):
        dx, dy = (qx - px) / 3, (qy - py) / 3
        ax, ay = px + dx, py + dy
        tip = (ax + dx * c - dy * s, ay + dx * s + dy * c)
        new += [(px, py), (ax, ay), tip, (ax + dx, ay + dy)]
    return new


def _sides(corners: list[Point]) -> zip:
    return zip(corners, corners[1:] + corners[:1])


def length(corners: list[Point]) -> float:
    """The length of the line around the shape."""
    return sum(dist(p, q) for p, q in _sides(corners))


def area(corners: list[Point]) -> float:
    """The area inside, for corners in counterclockwise order."""
    return sum(px * qy - qx * py for (px, py), (qx, qy) in _sides(corners)) / 2


def dimension(pieces: int, scale: float) -> float:
    """The dimension of a shape made of so many copies, each scale times smaller."""
    return log(pieces) / log(scale)
