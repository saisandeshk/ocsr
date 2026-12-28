from collections.abc import Iterable

Summary = dict[object, tuple[int, float]]


def partial(rows: Iterable[tuple[object, float | None]]) -> Summary:
    """The number and the sum of the known values for each key,
    from the pairs (key, value) of one machine."""
    summary: Summary = {}
    for key, value in rows:
        count, total = summary.get(key, (0, 0))
        summary[key] = (count, total) if value is None else (count + 1, total + value)
    return summary


def merge(a: Summary, b: Summary) -> Summary:
    """One summary for the rows of both. a and b stay as they are."""
    merged = dict(a)
    for key, (count, total) in b.items():
        before = merged.get(key, (0, 0))
        merged[key] = (before[0] + count, before[1] + total)
    return merged


def finish(summary: Summary) -> dict[object, float | None]:
    """The mean for each key, or None if it has no known value."""
    return {
        key: total / count if count else None for key, (count, total) in summary.items()
    }
