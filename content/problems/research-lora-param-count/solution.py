Shapes = dict[str, tuple[int, int]]


def trained(shapes: Shapes, targets: list[str], rank: int) -> int:
    """How many numbers are trained if each matrix whose name ends in a target gets
    a pair of this rank."""
    return rank * sum(out + into for out, into in chosen(shapes, targets))


def chosen(shapes: Shapes, targets: list[str]) -> list[tuple[int, int]]:
    fits = [
        shape for name, shape in shapes.items() if name.rsplit(".", 1)[-1] in targets
    ]
    if not fits:
        raise ValueError(f"no matrix of the model ends in one of {targets}")
    return fits


def best_rank(shapes: Shapes, targets: list[str], budget: int) -> int:
    """The largest rank with at most `budget` trained numbers,
    and no larger than any target allows."""
    return min(
        budget // trained(shapes, targets, 1), min(map(min, chosen(shapes, targets)))
    )


def file_size(shapes: Shapes, targets: list[str], rank: int, itemsize: int = 2) -> int:
    """The bytes of a file with all pairs."""
    return trained(shapes, targets, rank) * itemsize
