from collections.abc import Callable
from itertools import product


def availability(parts: dict[str, float], works: Callable[[set[str]], bool]) -> float:
    """The probability that the system works."""
    total = 0.0
    for state in product((True, False), repeat=len(parts)):
        if works({name for name, up in zip(parts, state) if up}):
            chance = 1.0
            for p, up in zip(parts.values(), state):
                chance *= p if up else 1 - p
            total += chance
    return total


def importance(
    parts: dict[str, float], works: Callable[[set[str]], bool]
) -> dict[str, float]:
    """What the system would gain if the part never failed, for each part."""
    now = availability(parts, works)
    return {name: availability(parts | {name: 1.0}, works) - now for name in parts}
