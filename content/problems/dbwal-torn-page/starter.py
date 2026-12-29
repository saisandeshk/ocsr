import random
import struct
import zlib


def seal(number: int, content: bytes) -> bytes:
    """The 4,096 bytes of a page: checksum, number, content."""
    ...


def is_whole(page: bytes) -> bool:
    """Whether the checksum of a page is right."""
    ...


def save(disk: "Disk", number: int, content: bytes) -> None:
    """Writes a page so that a crash at any moment can be repaired."""
    ...


def repair(disk: "Disk") -> None:
    """Mends the page that a crash may have torn."""
    ...


# Ready to use:


class Crash(Exception):
    """The power is gone."""


class Disk:
    """Pages of 4,096 bytes, written in sectors of 512 in any order. The power fails
    after `power` more sectors, or never if that is None."""

    def __init__(self, pages: list[bytes], seed: int = 0):
        self.pages = [bytes(page) for page in pages]
        self.journal = bytes(4096)
        self.power: int | None = None
        self._rng = random.Random(seed)

    def write(self, place: int | None, page: bytes) -> None:
        """Writes a page to its place, or into the journal if place is None."""
        for at in self._rng.sample(range(0, 4096, 512), 8):
            if self.power == 0:
                raise Crash
            if self.power is not None:
                self.power -= 1
            there = bytearray(self.journal if place is None else self.pages[place])
            there[at : at + 512] = page[at : at + 512]
            if place is None:
                self.journal = bytes(there)
            else:
                self.pages[place] = bytes(there)
