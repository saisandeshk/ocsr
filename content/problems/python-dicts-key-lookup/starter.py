from collections.abc import Hashable
from typing import Any


def same_key(a: Hashable, b: Hashable) -> bool:
    """Whether a dictionary takes a and b for the same key."""
    ...


def count_values(values: list[Any]) -> list[tuple[Any, int]]:
    """How often each value occurs, as (value, count) in the order of the first ones.

    Types are kept apart, all nan are one.
    """
    ...
