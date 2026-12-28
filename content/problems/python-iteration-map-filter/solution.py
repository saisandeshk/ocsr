from collections.abc import Callable, Iterable, Iterator
from typing import Any


def my_map(function: Callable[..., Any], *sources: Iterable) -> Iterator:
    """Hands out function(x, y, …) for the items of all sources, side by side,
    until the shortest one ends."""
    for args in zip(*sources):
        yield function(*args)


def my_filter(predicate: Callable[[Any], Any] | None, items: Iterable) -> Iterator:
    """Hands out the items for which the predicate is true.

    With None, those that count as true themselves.
    """
    predicate = predicate or bool
    for item in items:
        if predicate(item):
            yield item
