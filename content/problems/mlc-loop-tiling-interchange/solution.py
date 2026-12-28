import itertools
from collections.abc import Iterable, Iterator


def trace(n: int, order: str, tile: int | None = None) -> Iterator[int]:
    """The addresses of A[i, k], B[k, j] and C[i, j] for each step of a matrix product
    with loops in this order, tile after tile if there is a size for them."""
    tile = tile or n
    for starts in itertools.product(range(0, n, tile), repeat=3):
        inside = [range(start, min(start + tile, n)) for start in starts]
        for values in itertools.product(*inside):
            at = dict(zip(order, values))
            i, j, k = at["i"], at["j"], at["k"]
            yield i * n + k
            yield n * n + k * n + j
            yield 2 * n * n + i * n + j


def misses(addresses: Iterable[int], lines: int, width: int) -> int:
    """How often the line of an address is not in a cache with so many lines,
    which drops the longest unused one."""
    cache: dict[int, None] = {}
    count = 0
    for address in addresses:
        line = address // width
        if line in cache:
            del cache[line]
        else:
            count += 1
            if len(cache) == lines:
                del cache[next(iter(cache))]
        cache[line] = None
    return count
