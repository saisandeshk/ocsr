def home(
    size: float, levels: list[tuple[str, float, float]]
) -> tuple[str, float, float]:
    """The first level (name, bytes it holds, bytes per second) that has room
    for so many bytes."""
    return next(level for level in levels if size <= level[1])


def seconds(
    size: float,
    passes: int,
    block: float,
    levels: list[tuple[str, float, float]],
    start: float,
) -> float:
    """How long the reading takes if all passes over one block come before
    the next block."""
    whole, rest = divmod(size, block)
    total = 0.0
    for bytes_, times in ((block, whole), (rest, 1)):
        if bytes_ and times:
            first = bytes_ / levels[-1][2]
            again = bytes_ / home(bytes_, levels)[2]
            total += times * (passes * start + first + (passes - 1) * again)
    return total


def best_block(
    size: float, passes: int, levels: list[tuple[str, float, float]], start: float
) -> tuple[float, float]:
    """The size of block with the least time, out of the sizes of the levels
    and the whole array, and that time."""
    sizes = [holds for _, holds, _ in levels if holds < size] + [size]
    return min(
        ((block, seconds(size, passes, block, levels, start)) for block in sizes),
        key=lambda x: x[1],
    )
