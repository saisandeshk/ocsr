def costs(
    steps: list[tuple[int, int]], read: float, write: float, cached: float | None = None
) -> list[float]:
    """What each step of a run costs in dollars. Prices are for a million tokens."""
    ...


def affordable(
    budget: float,
    step: tuple[int, int],
    read: float,
    write: float,
    cached: float | None = None,
) -> int:
    """How many steps of this kind a run can have before it costs more
    than the budget."""
    ...
