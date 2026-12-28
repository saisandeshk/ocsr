import time
from collections.abc import Callable
from typing import Any


class GaveUp(Exception):
    """All tries failed. Has .attempts, and the last error as its cause."""

    def __init__(self, attempts: int):
        ...


def retry(
    function: Callable[[], Any],
    attempts: int,
    on: type[Exception] | tuple[type[Exception], ...],
    wait: float = 1.0,
    sleep: Callable[[float], Any] = time.sleep,
) -> Any:
    """What function() returns.

    After an error of the kinds in on it waits, twice as long each time,
    and tries again.
    """
    ...
