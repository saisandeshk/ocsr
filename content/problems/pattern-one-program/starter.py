from collections.abc import Callable
from typing import TypeVar

T = TypeVar("T")


def repeat(combine: Callable[[T, T], T], x: T, n: int) -> T:
    """x combined with itself, n times x in a row, in at most 2 * log2(n) steps."""
    ...


def cheapest(roads: list[list[float]], steps: int) -> list[list[float]]:
    """The lowest price from each place to each other one on exactly so many roads."""
    ...
