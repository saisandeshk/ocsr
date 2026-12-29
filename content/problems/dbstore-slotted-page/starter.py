import struct


class Page:
    """Rows of different lengths in a block of bytes, each found by its slot."""

    def __init__(self, data: bytearray):
        """The page that these bytes are. All zeros are an empty page."""
        ...

    def insert(self, row: bytes) -> int | None:
        """Stores a row and returns its slot, or None if the page has no room."""
        ...

    def read(self, slot: int) -> bytes | None:
        """The row in this slot, or None if it was deleted."""
        ...

    def delete(self, slot: int) -> None:
        """Frees the slot and the bytes of its row."""
        ...

    def update(self, slot: int, row: bytes) -> bool:
        """Puts another row into the slot. False if there is no room for it."""
        ...
