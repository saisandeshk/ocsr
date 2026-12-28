def profile(
    events: list[tuple[str, float, float]],
) -> dict[str, tuple[int, float, float]]:
    """For each name the number of calls, the time from beginning to end,
    and the time in the function itself.

    events: (name, start, end) of one thread, in any order.
    """
    ...


def gain(seen: dict[str, tuple[int, float, float]], name: str, factor: float) -> float:
    """How many times as fast the whole program gets if the function itself gets
    `factor` times as fast."""
    ...
