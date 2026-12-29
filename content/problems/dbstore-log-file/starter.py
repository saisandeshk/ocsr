import json
import struct
import zlib


def record(body: bytes) -> bytes:
    """The length of the body, its checksum, and the body."""
    ...


def read_log(file: bytes | bytearray) -> tuple[list[bytes], int]:
    """The bodies of all good records from the beginning up to the first bad one, and
    how many bytes these records take."""
    ...


class Store:
    """Values under keys, in a file that only grows."""

    def __init__(self, file: bytearray):
        """Opens the file, with all changes in it that were complete."""
        ...

    def get(self, key: str) -> int | float | str | None:
        """The value of the key, or None."""
        ...

    def set(self, key: str, value: int | float | str) -> None:
        """Gives the key a value."""
        ...

    def delete(self, key: str) -> None:
        """Removes the key, if it is there."""
        ...
