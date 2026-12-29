from math import dist, sqrt

Point = tuple[float, float]


def line_line(a: Point, b: Point, c: Point, d: Point) -> Point | None:
    """The point in which the lines through a, b and through c, d meet."""
    ux, uy, vx, vy = b[0] - a[0], b[1] - a[1], d[0] - c[0], d[1] - c[1]
    turn = ux * vy - uy * vx
    if turn == 0:
        return None
    t = ((c[0] - a[0]) * vy - (c[1] - a[1]) * vx) / turn
    return a[0] + t * ux, a[1] + t * uy


def line_circle(a: Point, b: Point, center: Point, through: Point) -> list[Point]:
    """The points in which the line through a and b meets the circle around center
    through another point, in the direction from a to b."""
    length = dist(a, b)
    ux, uy = (b[0] - a[0]) / length, (b[1] - a[1]) / length
    # The foot is the point of the line that is closest to the center.
    along = (center[0] - a[0]) * ux + (center[1] - a[1]) * uy
    foot = (a[0] + along * ux, a[1] + along * uy)
    rest = dist(center, through) ** 2 - dist(center, foot) ** 2
    if rest < 0:
        return []
    h = sqrt(rest)
    return [(foot[0] + s * ux, foot[1] + s * uy) for s in (-h, h)]


def circle_circle(
    center1: Point, through1: Point, center2: Point, through2: Point
) -> list[Point]:
    """The points in which two circles meet, the one to the left of the way from
    center1 to center2 first."""
    r1, r2, d = dist(center1, through1), dist(center2, through2), dist(center1, center2)
    ux, uy = (center2[0] - center1[0]) / d, (center2[1] - center1[1]) / d
    along = (r1**2 - r2**2 + d**2) / (2 * d)
    foot = (center1[0] + along * ux, center1[1] + along * uy)
    # The common points lie on the line through the foot, seen from the left.
    left, right = (foot[0] - uy, foot[1] + ux), (foot[0] + uy, foot[1] - ux)
    return line_circle(left, right, center1, through1)


def midpoint(a: Point, b: Point) -> Point:
    """The middle between two points."""
    return line_line(a, b, *circle_circle(a, b, b, a))


def pentagon(center: Point, corner: Point) -> list[Point]:
    """The corners of the regular pentagon, from this one on counterclockwise."""
    opposite = line_circle(corner, center, center, corner)[1]
    p, q = circle_circle(corner, opposite, opposite, corner)
    u, v = line_circle(p, q, center, corner)
    e = line_circle(u, v, midpoint(center, u), corner)[1]
    corners = [corner, circle_circle(center, corner, corner, e)[0]]
    for _ in range(3):
        last, before = corners[-1], corners[-2]
        corners.append(circle_circle(center, corner, last, before)[0])
    return corners
