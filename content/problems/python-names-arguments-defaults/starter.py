from collections.abc import Callable
from typing import Any


def collect(item: Any, into: list | None = None) -> list:
    """Appends the item to the list and returns it. Without a list, to a new one."""
    ...


def risky_defaults(function: Callable) -> list[str]:
    """The parameters whose default is a list, a dict, a set or a bytearray,
    which all calls would share."""
    ...
