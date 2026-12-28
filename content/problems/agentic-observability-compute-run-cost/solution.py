def costs(
    steps: list[tuple[int, int]], read: float, write: float, cached: float | None = None
) -> list[float]:
    """What each step of a run costs in dollars. Prices are for a million tokens."""
    result, known, wrote = [], 0, 0
    for new, written in steps:
        old_price = read if cached is None else cached
        result.append(
            (known * old_price + (wrote + new) * read + written * write) / 1e6
        )
        known, wrote = known + wrote + new, written
    return result


def affordable(
    budget: float,
    step: tuple[int, int],
    read: float,
    write: float,
    cached: float | None = None,
) -> int:
    """How many steps of this kind a run can have before it costs more
    than the budget."""
    old_price = read if cached is None else cached
    new, written = step
    n, spent, known, wrote = 0, 0.0, 0, 0
    while True:
        spent += (known * old_price + (wrote + new) * read + written * write) / 1e6
        if spent > budget:
            return n
        n, known, wrote = n + 1, known + wrote + new, written
