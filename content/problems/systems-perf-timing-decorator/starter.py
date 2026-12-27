from collections.abc import Callable
from typing import Any


def timed(func: Callable) -> Callable[..., tuple[Any, float]]:
    """The same function, but it returns the pair (result, seconds)."""
    ...
