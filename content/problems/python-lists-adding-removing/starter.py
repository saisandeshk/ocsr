from collections.abc import Callable
from typing import Any


def drop(items: list, unwanted: Callable[[Any], bool]) -> int:
    """Removes all items from the list for which unwanted(item) is true, in place.

    Returns how many there were.
    """
    ...


def expire(sessions: dict[str, float], now: float) -> list[str]:
    """Removes the sessions that end at `now` or earlier, in place.

    Returns their names, in the order of the dictionary.
    """
    ...
