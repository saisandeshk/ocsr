import hashlib
from collections.abc import Iterable

import numpy as np

Item = str | int


class Sketch:
    """Estimates how often each item came, with a table of fixed size."""

    def __init__(self, width: int, depth: int):
        ...

    def add(self, item: Item, times: int = 1) -> None:
        """Counts an item."""
        ...

    def count(self, item: Item) -> int:
        """An estimate that is never too small."""
        ...

    def merge(self, other: "Sketch") -> "Sketch":
        """A new sketch with the counts of both."""
        ...


def heaviest(stream: Iterable[Item], k: int, sketch: Sketch) -> list[tuple[int, Item]]:
    """The k items with the largest estimates, while at most k are stored."""
    ...


# Ready to use:


def column(item: Item, row: int, width: int) -> int:
    """The column of an item in a row. Each row has a hash function of its own."""
    data = f"{row}:{item!r}".encode()
    digest = hashlib.blake2b(data, digest_size=8).digest()
    return int.from_bytes(digest) % width
