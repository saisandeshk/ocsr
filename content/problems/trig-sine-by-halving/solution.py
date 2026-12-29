from math import sqrt

Point = tuple[float, float]


def add(p: Point, q: Point) -> Point:
    """The point on the circle for the sum of the angles of p and q."""
    (c1, s1), (c2, s2) = p, q
    return c1 * c2 - s1 * s2, s1 * c2 + c1 * s2


def halve(p: Point) -> Point:
    """The point for half of the angle, which is at most half a turn."""
    c, s = p
    half = sqrt((1 + c) / 2)
    return half, s / (2 * half) if half else 1.0


def point(turn: float) -> Point:
    """The point (cosine, sine) for an angle, given as a fraction of a full turn."""
    total, piece = (1.0, 0.0), (-1.0, 0.0)
    while turn:
        turn *= 2
        if turn >= 1:
            total = add(total, piece)
            turn -= 1
        piece = halve(piece)
    return total
