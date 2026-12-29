from math import dist

Point = tuple[float, float]


def split(control: list[Point], t: float) -> tuple[list[Point], list[Point]]:
    """The control points of the parts before and after the time t."""
    left, right = [control[0]], [control[-1]]
    while len(control) > 1:
        control = [(px + t * (qx - px), py + t * (qy - py))
                   for (px, py), (qx, qy) in zip(control, control[1:])]
        left.append(control[0])
        right.append(control[-1])
    return left, right[::-1]


def point(control: list[Point], t: float) -> Point:
    """The point of the curve at the time t."""
    return split(control, t)[0][-1]


def _distance(p: Point, a: Point, b: Point) -> float:
    dx, dy = b[0] - a[0], b[1] - a[1]
    square = dx * dx + dy * dy
    s = ((p[0] - a[0]) * dx + (p[1] - a[1]) * dy) / square if square else 0
    s = min(1, max(0, s))
    return dist(p, (a[0] + s * dx, a[1] + s * dy))


def polyline(control: list[Point], tolerance: float) -> list[Point]:
    """Points on the curve; straight lines between them are close enough to it."""
    a, b = control[0], control[-1]
    if all(_distance(p, a, b) <= tolerance for p in control):
        return [a, b]
    left, right = split(control, 0.5)
    return polyline(left, tolerance) + polyline(right, tolerance)[1:]
