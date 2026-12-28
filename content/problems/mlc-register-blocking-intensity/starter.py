def registers(v: int, n: int) -> int:
    """How many vector registers a block of v vectors by n columns needs,
    with its working numbers."""
    ...


def work_per_load(v: int, n: int) -> float:
    """Vector operations per load in one step of a block of v vectors by n columns."""
    ...


def best_block(count: int, delay: int) -> tuple[int, int]:
    """The (v, n) with the most work per load that fits into count registers and has
    at least delay vectors."""
    ...
