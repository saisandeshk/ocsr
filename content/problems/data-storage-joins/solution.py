from collections import defaultdict
from collections.abc import Hashable, Iterable, Iterator


def join(
    small: Iterable[tuple], large: Iterable[tuple], parts: int, disk: "Disk"
) -> Iterator[tuple]:
    """Yields a row of small + a row of large without its key,
    for all pairs with the same key (the first entry).

    Both tables are split into parts on the disk,
    and only one part of `small` is in memory at a time.
    """
    for table, rows in ("small", small), ("large", large):
        for row in rows:
            disk.append((table, hash(row[0]) % parts), row)

    for part in range(parts):
        partners = defaultdict(list)
        for row in disk.read(("small", part)):
            partners[row[0]].append(row)
        for key, *rest in disk.read(("large", part)):
            for row in partners.get(key, []):
                yield (*row, *rest)


# Ready to use:


class Disk:
    """Files with rows. It has a lot of room, unlike the memory."""

    def __init__(self):
        self.files: dict[Hashable, list[tuple]] = {}

    def append(self, name: Hashable, row: tuple) -> None:
        """Writes a row to the end of a file."""
        self.files.setdefault(name, []).append(row)

    def read(self, name: Hashable) -> Iterator[tuple]:
        """The rows of a file, one after the other."""
        yield from self.files.get(name, [])
