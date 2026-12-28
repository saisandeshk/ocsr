from collections.abc import Callable
from typing import Any


def drop(items: list, unwanted: Callable[[Any], bool]) -> int:
    """Removes all items from the list for which unwanted(item) is true, in place.

    Returns how many there were.
    """
    before = len(items)
    items[:] = [item for item in items if not unwanted(item)]
    return before - len(items)


def expire(sessions: dict[str, float], now: float) -> list[str]:
    """Removes the sessions that end at `now` or earlier, in place.

    Returns their names, in the order of the dictionary.
    """
    over = [name for name, end in sessions.items() if end <= now]
    for name in over:
        del sessions[name]
    return over
