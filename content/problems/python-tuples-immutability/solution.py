from collections.abc import Hashable
from typing import Any


def freeze(value: Any) -> Hashable:
    """A key for a value made of dictionaries, lists, tuples, sets and plain values:
    equal for the same content."""
    if isinstance(value, dict):
        return "dict", frozenset((key, freeze(item)) for key, item in value.items())
    if isinstance(value, (set, frozenset)):
        return "set", frozenset(freeze(item) for item in value)
    if isinstance(value, (list, tuple)):
        return "list", tuple(freeze(item) for item in value)
    return value


def first_runs(configs: list[Any]) -> list[int]:
    """For each of the settings, the position of the first ones in the list
    that are the same."""
    first: dict[Hashable, int] = {}
    return [first.setdefault(freeze(config), i) for i, config in enumerate(configs)]
