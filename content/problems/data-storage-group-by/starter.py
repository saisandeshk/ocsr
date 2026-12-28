from collections.abc import Iterable

Summary = dict[object, tuple[int, float]]


def partial(rows: Iterable[tuple[object, float | None]]) -> Summary:
    """The number and the sum of the known values for each key,
    from the pairs (key, value) of one machine."""
    ...


def merge(a: Summary, b: Summary) -> Summary:
    """One summary for the rows of both. a and b stay as they are."""
    ...


def finish(summary: Summary) -> dict[object, float | None]:
    """The mean for each key, or None if it has no known value."""
    ...
