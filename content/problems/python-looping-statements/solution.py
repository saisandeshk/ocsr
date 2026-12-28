from collections.abc import Iterable
from itertools import chain


def outages(up: Iterable[bool]) -> list[tuple[int, int]]:
    """Each stretch of minutes without an answer as (start, stop),
    stop being the first minute after it."""
    found: list[tuple[int, int]] = []
    start = None
    # One more answer after the end closes an outage that is still open.
    for minute, answers in enumerate(chain(up, [True])):
        if start is None and not answers:
            start = minute
        elif start is not None and answers:
            found.append((start, minute))
            start = None
    return found


def longest(up: Iterable[bool]) -> tuple[int, int] | None:
    """The longest outage, the earliest of equal ones, or None if there was none."""
    return max(outages(up), key=lambda pair: pair[1] - pair[0], default=None)
