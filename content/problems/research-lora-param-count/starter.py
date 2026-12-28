Shapes = dict[str, tuple[int, int]]


def trained(shapes: Shapes, targets: list[str], rank: int) -> int:
    """How many numbers are trained if each matrix whose name ends in a target gets
    a pair of this rank."""
    ...


def best_rank(shapes: Shapes, targets: list[str], budget: int) -> int:
    """The largest rank with at most `budget` trained numbers,
    and no larger than any target allows."""
    ...


def file_size(shapes: Shapes, targets: list[str], rank: int, itemsize: int = 2) -> int:
    """The bytes of a file with all pairs."""
    ...
