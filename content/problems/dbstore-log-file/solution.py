import json
import struct
import zlib


def record(body: bytes) -> bytes:
    """The length of the body, its checksum, and the body."""
    length = struct.pack(">I", len(body))
    return length + struct.pack(">I", zlib.crc32(length + body)) + body


def read_log(file: bytes | bytearray) -> tuple[list[bytes], int]:
    """The bodies of all good records from the beginning up to the first bad one, and
    how many bytes these records take."""
    bodies, at = [], 0
    while at + 8 <= len(file):
        (length,) = struct.unpack(">I", file[at : at + 4])
        body = bytes(file[at + 8 : at + 8 + length])
        if record(body) != file[at : at + 8 + length]:
            break
        bodies.append(body)
        at += 8 + length
    return bodies, at


class Store:
    """Values under keys, in a file that only grows."""

    def __init__(self, file: bytearray):
        """Opens the file, with all changes in it that were complete."""
        self.file = file
        self.data: dict[str, int | float | str] = {}
        bodies, good = read_log(file)
        del file[good:]
        for body in bodies:
            self._apply(*json.loads(body))

    def get(self, key: str) -> int | float | str | None:
        """The value of the key, or None."""
        return self.data.get(key)

    def set(self, key: str, value: int | float | str) -> None:
        """Gives the key a value."""
        self._write(key, value)

    def delete(self, key: str) -> None:
        """Removes the key, if it is there."""
        if key in self.data:
            self._write(key, None)

    def _write(self, key, value):
        self.file += record(json.dumps([key, value]).encode())
        self._apply(key, value)

    def _apply(self, key, value):
        if value is None:
            self.data.pop(key, None)
        else:
            self.data[key] = value
