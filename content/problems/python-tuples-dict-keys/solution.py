Cells = set[tuple[int, int]]


def step(alive: Cells) -> Cells:
    """The next generation of the living cells (row, column)."""
    neighbors: dict[tuple[int, int], int] = {}
    for row, column in alive:
        for r in (row - 1, row, row + 1):
            for c in (column - 1, column, column + 1):
                if (r, c) != (row, column):
                    neighbors[r, c] = neighbors.get((r, c), 0) + 1
    return {
        square
        for square, n in neighbors.items()
        if n == 3 or n == 2 and square in alive
    }


def repeats(alive: Cells, limit: int) -> tuple[int, int] | None:
    """The numbers (first, again) of the earliest two equal generations,
    or None if there are none up to `limit`."""
    seen: dict[frozenset[tuple[int, int]], int] = {}
    for number in range(limit + 1):
        world = frozenset(alive)
        if world in seen:
            return seen[world], number
        seen[world] = number
        alive = step(alive)
    return None
