import math


def grid_for(shape: tuple[int, ...], block: tuple[int, ...]) -> tuple[int, ...]:
    """How many blocks each axis needs, so that every element has a thread."""
    return tuple((n + b - 1) // b for n, b in zip(shape, block))


def idle_threads(shape: tuple[int, ...], block: tuple[int, ...]) -> int:
    """How many threads of the whole grid have no element."""
    return math.prod(grid_for(shape, block)) * math.prod(block) - math.prod(shape)


def owner(
    index: tuple[int, ...], block: tuple[int, ...]
) -> tuple[tuple[int, ...], tuple[int, ...]]:
    """Which block, and which thread in it, takes the element at index."""
    return tuple(i // b for i, b in zip(index, block)), tuple(
        i % b for i, b in zip(index, block)
    )
