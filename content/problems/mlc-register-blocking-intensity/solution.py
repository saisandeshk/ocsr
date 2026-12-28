def registers(v: int, n: int) -> int:
    """How many vector registers a block of v vectors by n columns needs,
    with its working numbers."""
    return v * n + v + 1


def work_per_load(v: int, n: int) -> float:
    """Vector operations per load in one step of a block of v vectors by n columns."""
    return v * n / (v + n)


def best_block(count: int, delay: int) -> tuple[int, int]:
    """The (v, n) with the most work per load that fits into count registers and has
    at least delay vectors."""
    fits = [
        (v, n)
        for v in range(1, count + 1)
        for n in range(1, count + 1)
        if registers(v, n) <= count and v * n >= delay
    ]
    if not fits:
        raise ValueError(f"no block with {delay} vectors fits into {count} registers")
    return max(fits, key=lambda block: work_per_load(*block))
