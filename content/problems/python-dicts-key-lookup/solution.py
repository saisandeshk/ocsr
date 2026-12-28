from collections.abc import Hashable
from typing import Any


def same_key(a: Hashable, b: Hashable) -> bool:
    """Whether a dictionary takes a and b for the same key."""
    return hash(a) == hash(b) and (a is b or bool(a == b))


def count_values(values: list[Any]) -> list[tuple[Any, int]]:
    """How often each value occurs, as (value, count) in the order of the first ones.

    Types are kept apart, all nan are one.
    """
    found: dict[Hashable, tuple[Any, int]] = {}
    for value in values:
        key = type(value), None if value != value else value
        first, count = found.get(key, (value, 0))
        found[key] = first, count + 1
    return list(found.values())
