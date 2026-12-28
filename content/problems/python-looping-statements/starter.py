from collections.abc import Iterable
from itertools import chain


def outages(up: Iterable[bool]) -> list[tuple[int, int]]:
    """Each stretch of minutes without an answer as (start, stop),
    stop being the first minute after it."""
    ...


def longest(up: Iterable[bool]) -> tuple[int, int] | None:
    """The longest outage, the earliest of equal ones, or None if there was none."""
    ...
