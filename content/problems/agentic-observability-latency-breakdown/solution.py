from collections import defaultdict


def busy(spans: list[tuple[str, float, float]]) -> dict[str, float]:
    """The sum of the durations of all spans of a name."""
    total = defaultdict(float)
    for name, start, end in spans:
        total[name] += end - start
    return dict(total)


def waited(spans: list[tuple[str, float, float]]) -> dict[str, float]:
    """How much of the time was spent waiting for each name, found from the end."""
    total = defaultdict(float)
    now = max((end for _, _, end in spans), default=0)
    while ended := [x for x in spans if x[2] <= now]:
        name, start, end = min(ended, key=lambda x: (-x[2], x[1]))
        total["nothing"] += now - end
        total[name] += end - start
        now = start
    total["nothing"] += now
    return {name: seconds for name, seconds in total.items() if seconds > 0}
