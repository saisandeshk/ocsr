from collections.abc import Callable
from itertools import product


def availability(parts: dict[str, float], works: Callable[[set[str]], bool]) -> float:
    """The probability that the system works."""
    ...


def importance(
    parts: dict[str, float], works: Callable[[set[str]], bool]
) -> dict[str, float]:
    """What the system would gain if the part never failed, for each part."""
    ...
