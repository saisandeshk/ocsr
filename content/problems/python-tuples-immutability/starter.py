from collections.abc import Hashable
from typing import Any


def freeze(value: Any) -> Hashable:
    """A key for a value made of dictionaries, lists, tuples, sets and plain values:
    equal for the same content."""
    ...


def first_runs(configs: list[Any]) -> list[int]:
    """For each of the settings, the position of the first ones in the list
    that are the same."""
    ...
