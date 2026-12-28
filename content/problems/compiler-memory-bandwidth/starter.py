def home(
    size: float, levels: list[tuple[str, float, float]]
) -> tuple[str, float, float]:
    """The first level (name, bytes it holds, bytes per second) that has room
    for so many bytes."""
    ...


def seconds(
    size: float,
    passes: int,
    block: float,
    levels: list[tuple[str, float, float]],
    start: float,
) -> float:
    """How long the reading takes if all passes over one block come before
    the next block."""
    ...


def best_block(
    size: float, passes: int, levels: list[tuple[str, float, float]], start: float
) -> tuple[float, float]:
    """The size of block with the least time, out of the sizes of the levels
    and the whole array, and that time."""
    ...
