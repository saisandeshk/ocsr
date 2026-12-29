from collections.abc import Callable
from typing import TypeVar

T = TypeVar("T")


def repeat(combine: Callable[[T, T], T], x: T, n: int) -> T:
    """x combined with itself, n times x in a row, in at most 2 * log2(n) steps."""
    if n == 1:
        return x
    half = repeat(combine, x, n // 2)
    twice = combine(half, half)
    return combine(twice, x) if n % 2 else twice


def cheapest(roads: list[list[float]], steps: int) -> list[list[float]]:
    """The lowest price from each place to each other one on exactly so many roads."""

    def join(A, B):
        columns = list(zip(*B))
        return [[min(a + b for a, b in zip(row, col)) for col in columns] for row in A]

    return repeat(join, [list(row) for row in roads], steps)
