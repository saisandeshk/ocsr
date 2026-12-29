Turn = tuple[int, ...]


def cube() -> list[Turn]:
    """All turns of a cube, as permutations of the faces
    0 top, 1 bottom, 2 front, 3 back, 4 left, 5 right."""
    ...


def paintings(group: list[Turn], colors: int) -> int:
    """How many paintings are different, if the turns of the group do not count."""
    ...


def necklaces(beads: int, colors: int) -> int:
    """How many rings of beads are different, turned around and turned over."""
    ...
