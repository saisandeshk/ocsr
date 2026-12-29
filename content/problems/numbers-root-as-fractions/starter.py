from collections.abc import Iterable, Iterator
from itertools import islice
from math import isqrt


def terms(n: int, count: int) -> list[int]:
    """The first terms of the continued fraction of the square root of n."""
    ...


def fractions_of(terms: list[int]) -> list[tuple[int, int]]:
    """The fractions (p, q) that one gets by stopping after each of the terms."""
    ...


def riddle(n: int) -> tuple[int, int]:
    """The smallest x and y > 0 with x**2 - n * y**2 == 1."""
    ...
