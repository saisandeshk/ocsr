def profile(
    events: list[tuple[str, float, float]],
) -> dict[str, tuple[int, float, float]]:
    """For each name the number of calls, the time from beginning to end,
    and the time in the function itself.

    events: (name, start, end) of one thread, in any order.
    """
    seen: dict[str, tuple[int, float, float]] = {}
    open_calls: list[tuple[str, float]] = []
    for name, start, end in sorted(events, key=lambda event: (event[1], -event[2])):
        while open_calls and open_calls[-1][1] <= start:
            open_calls.pop()
        length = end - start
        calls, total, own = seen.get(name, (0, 0, 0))
        within_itself = any(other == name for other, _ in open_calls)
        seen[name] = calls + 1, total + (0 if within_itself else length), own + length
        if open_calls:
            caller = open_calls[-1][0]
            calls, total, own = seen[caller]
            seen[caller] = calls, total, own - length
        open_calls.append((name, end))
    return seen


def gain(seen: dict[str, tuple[int, float, float]], name: str, factor: float) -> float:
    """How many times as fast the whole program gets if the function itself gets
    `factor` times as fast."""
    whole = sum(own for _, _, own in seen.values())
    own = seen[name][2]
    return whole / (whole - own + own / factor)
