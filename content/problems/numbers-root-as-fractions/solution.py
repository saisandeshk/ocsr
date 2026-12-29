from collections.abc import Iterable, Iterator
from itertools import islice
from math import isqrt


def terms(n: int, count: int) -> list[int]:
    """The first terms of the continued fraction of the square root of n."""
    return list(islice(_terms(n), count))


def _terms(n: int) -> Iterator[int]:
    first = isqrt(max(n, 0))
    if n < 2 or first * first == n:
        raise ValueError("the root is a whole number, or there is none")
    m, d, a = 0, 1, first
    while True:
        yield a
        m = d * a - m
        d = (n - m * m) // d
        a = (first + m) // d


def fractions_of(terms: list[int]) -> list[tuple[int, int]]:
    """The fractions (p, q) that one gets by stopping after each of the terms."""
    return list(_fractions(terms))


def _fractions(terms: Iterable[int]) -> Iterator[tuple[int, int]]:
    p, q, p_old, q_old = 1, 0, 0, 1
    for a in terms:
        p, q, p_old, q_old = a * p + p_old, a * q + q_old, p, q
        yield p, q


def riddle(n: int) -> tuple[int, int]:
    """The smallest x and y > 0 with x**2 - n * y**2 == 1."""
    return next((x, y) for x, y in _fractions(_terms(n)) if x * x - n * y * y == 1)
