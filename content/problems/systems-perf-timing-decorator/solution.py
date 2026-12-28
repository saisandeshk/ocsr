import functools
import time
from collections.abc import Callable
from typing import Any


def timed(func: Callable) -> Callable[..., tuple[Any, float]]:
    """The same function, but it returns the pair (result, seconds)."""

    @functools.wraps(func)
    def new(*args, **kwargs):
        start = time.perf_counter()
        result = func(*args, **kwargs)
        return result, time.perf_counter() - start

    return new
