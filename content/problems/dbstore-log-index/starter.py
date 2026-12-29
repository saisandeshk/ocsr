import json


class Store:
    """Values under keys in a file that only grows, with an index in memory."""

    def __init__(self, disk: "Disk"):
        """Opens the file and builds the index from it."""
        ...

    def get(self, key: str) -> object | None:
        """The value of the key, or None. At most one read."""
        ...

    def set(self, key: str, value: object) -> None:
        """Gives the key a value."""
        ...

    def delete(self, key: str) -> None:
        """Removes the key, if it is there."""
        ...

    def compact(self, disk: "Disk") -> "Store":
        """A store on the empty disk with the newest record of every key."""
        ...


# Ready to use:


def pack(key: str, value: object) -> bytes:
    """A record: the length of the body in 6 digits, and the body."""
    body = json.dumps([key, value]).encode()
    return b"%06d" % len(body) + body


class Disk:
    """A file that counts what is read from it."""

    def __init__(self):
        self.file = bytearray()
        self.reads = self.bytes_read = 0

    def append(self, data: bytes) -> int:
        """Adds bytes at the end and returns where they begin."""
        self.file += data
        return len(self.file) - len(data)

    def read(self, at: int, length: int) -> bytes:
        """So many bytes from this place on."""
        self.reads += 1
        self.bytes_read += length
        return bytes(self.file[at : at + length])

    def size(self) -> int:
        """The length of the file."""
        return len(self.file)
