def cheapest(plans: dict[str, tuple[float, float]]) -> list[tuple[str, float, float]]:
    """The plans that are the cheapest somewhere, as (name, start, end)."""
    ...


def least_regret(
    plans: dict[str, tuple[float, float]], low: float, high: float
) -> tuple[str, float]:
    """The plan whose largest regret between the two loads is the smallest."""
    ...
