from fractions import Fraction

Point = tuple[Fraction, Fraction]
Mirror = tuple[Point, Point]


def reflect(x: Point, mirror: Mirror) -> Point:
    """The image of a point in the mirror that exchanges two points."""
    ...


def mirrors(before: list[Point], after: list[Point]) -> list[Mirror]:
    """As few mirrors as possible that carry the corners of one triangle to those of
    another one, one after the other."""
    ...


def kind(before: list[Point], after: list[Point]) -> str:
    """The sort of move: "nothing", "mirror", "shift", "turn" or "glide"."""
    ...
