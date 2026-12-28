import time
from collections.abc import Callable
from typing import Any


class GaveUp(Exception):
    """All tries failed. Has .attempts, and the last error as its cause."""

    def __init__(self, attempts: int):
        super().__init__(f"gave up after {attempts} attempts")
        self.attempts = attempts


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
    if attempts < 1:
        raise ValueError(f"attempts is {attempts}, and at least one is needed")
    for attempt in range(1, attempts + 1):
        try:
            return function()
        except on as problem:
            if attempt == attempts:
                raise GaveUp(attempts) from problem
            sleep(wait * 2 ** (attempt - 1))
