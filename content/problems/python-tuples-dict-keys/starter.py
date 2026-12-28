Cells = set[tuple[int, int]]


def step(alive: Cells) -> Cells:
    """The next generation of the living cells (row, column)."""
    ...


def repeats(alive: Cells, limit: int) -> tuple[int, int] | None:
    """The numbers (first, again) of the earliest two equal generations,
    or None if there are none up to `limit`."""
    ...
