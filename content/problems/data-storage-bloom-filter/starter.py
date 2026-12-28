import hashlib


class BloomFilter:
    """Remembers items in a few bits each.

    It may take a foreign item for a known one, but never the reverse.
    """

    def __init__(self, size: int, hashes: int):
        """A row of `size` bits, all 0, in the bytearray `bits`.

        Each item has `hashes` places in it.
        """
        ...

    def add(self, item: str) -> None:
        """Sets the bits at all places of the item."""
        ...

    def may_contain(self, item: str) -> bool:
        """False: certainly never added. True: perhaps."""
        ...


def size_for(items: int, error: float) -> tuple[int, int]:
    """(size, hashes) of a filter that is wrong with this probability after
    so many items."""
    ...


# Ready to use:


def places(item: str, hashes: int, size: int) -> list[int]:
    """The places of an item in a row of `size` bits,
    the same ones in every run of the program."""
    digest = hashlib.sha256(item.encode()).digest()
    start, step = int.from_bytes(digest[:8], "big"), int.from_bytes(digest[8:16], "big")
    return [(start + i * step) % size for i in range(hashes)]
