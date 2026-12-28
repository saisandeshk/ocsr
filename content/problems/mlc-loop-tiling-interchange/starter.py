import itertools
from collections.abc import Iterable, Iterator


def trace(n: int, order: str, tile: int | None = None) -> Iterator[int]:
    """The addresses of A[i, k], B[k, j] and C[i, j] for each step of a matrix product
    with loops in this order, tile after tile if there is a size for them."""
    ...


def misses(addresses: Iterable[int], lines: int, width: int) -> int:
    """How often the line of an address is not in a cache with so many lines,
    which drops the longest unused one."""
    ...
