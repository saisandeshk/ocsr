def grid_for(shape: tuple[int, ...], block: tuple[int, ...]) -> tuple[int, ...]:
    """How many blocks each axis needs, so that every element has a thread."""
    ...


def idle_threads(shape: tuple[int, ...], block: tuple[int, ...]) -> int:
    """How many threads of the whole grid have no element."""
    ...


def owner(
    index: tuple[int, ...], block: tuple[int, ...]
) -> tuple[tuple[int, ...], tuple[int, ...]]:
    """Which block, and which thread in it, takes the element at index."""
    ...
