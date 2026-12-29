import hashlib
from collections.abc import Iterable

import numpy as np

Item = str | int


class Sketch:
    """Estimates how often each item came, with a table of fixed size."""

    def __init__(self, width: int, depth: int):
        self.table = np.zeros((depth, width), dtype=np.int64)

    def add(self, item: Item, times: int = 1) -> None:
        """Counts an item."""
        self.table[self._fields(item)] += times

    def count(self, item: Item) -> int:
        """An estimate that is never too small."""
        return int(self.table[self._fields(item)].min())

    def merge(self, other: "Sketch") -> "Sketch":
        """A new sketch with the counts of both."""
        depth, width = self.table.shape
        both = Sketch(width, depth)
        both.table = self.table + other.table
        return both

    def _fields(self, item):
        """The rows and columns of the fields of an item."""
        depth, width = self.table.shape
        rows = list(range(depth))
        return rows, [column(item, row, width) for row in rows]


def heaviest(stream: Iterable[Item], k: int, sketch: Sketch) -> list[tuple[int, Item]]:
    """The k items with the largest estimates, while at most k are stored."""
    top: dict[Item, int] = {}
    bar = 0
    for item in stream:
        sketch.add(item)
        n = sketch.count(item)
        if item in top or len(top) < k:
            top[item] = n
        elif n > bar:
            weakest = min(top, key=top.get)
            bar = top[weakest]
            if n > bar:
                del top[weakest]
                top[item] = n
    return sorted(((n, item) for item, n in top.items()), key=lambda x: -x[0])


# Ready to use:


def column(item: Item, row: int, width: int) -> int:
    """The column of an item in a row. Each row has a hash function of its own."""
    data = f"{row}:{item!r}".encode()
    digest = hashlib.blake2b(data, digest_size=8).digest()
    return int.from_bytes(digest) % width
