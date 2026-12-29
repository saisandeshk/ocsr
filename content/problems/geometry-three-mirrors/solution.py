from fractions import Fraction

Point = tuple[Fraction, Fraction]
Mirror = tuple[Point, Point]


def reflect(x: Point, mirror: Mirror) -> Point:
    """The image of a point in the mirror that exchanges two points."""
    (px, py), (qx, qy) = mirror
    dx, dy = qx - px, qy - py
    # Twice the way from the middle of p and q to x, measured along q - p.
    along = (2 * x[0] - px - qx) * dx + (2 * x[1] - py - qy) * dy
    t = Fraction(along, dx * dx + dy * dy)
    return x[0] - t * dx, x[1] - t * dy


def mirrors(before: list[Point], after: list[Point]) -> list[Mirror]:
    """As few mirrors as possible that carry the corners of one triangle to those of
    another one, one after the other."""
    now, used = list(before), []
    for i, goal in enumerate(after):
        if now[i] != goal:
            used.append((now[i], goal))
            now = [reflect(x, used[-1]) for x in now]
    return used


def kind(before: list[Point], after: list[Point]) -> str:
    """The sort of move: "nothing", "mirror", "shift", "turn" or "glide"."""
    count = len(mirrors(before, after))
    if count != 2:
        return {0: "nothing", 1: "mirror", 3: "glide"}[count]
    (a, b, _), (c, d, _) = before, after
    same_way = all(b[i] - a[i] == d[i] - c[i] for i in (0, 1))
    return "shift" if same_way else "turn"
