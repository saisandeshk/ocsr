import json


class Store:
    """Values under keys in a file that only grows, with an index in memory."""

    def __init__(self, disk: "Disk"):
        """Opens the file and builds the index from it."""
        self.disk = disk
        self.index: dict[str, tuple[int, int]] = {}  # key -> where, and how long
        file, at = disk.read(0, disk.size()), 0
        while at < len(file):
            length = 6 + int(file[at : at + 6])
            key, value = json.loads(file[at + 6 : at + length])
            self._point(key, value, at, length)
            at += length

    def get(self, key: str) -> object | None:
        """The value of the key, or None. At most one read."""
        if key not in self.index:
            return None
        return json.loads(self.disk.read(*self.index[key])[6:])[1]

    def set(self, key: str, value: object) -> None:
        """Gives the key a value."""
        data = pack(key, value)
        self._point(key, value, self.disk.append(data), len(data))

    def delete(self, key: str) -> None:
        """Removes the key, if it is there."""
        if key in self.index:
            self.set(key, None)

    def compact(self, disk: "Disk") -> "Store":
        """A store on the empty disk with the newest record of every key."""
        for at, length in sorted(self.index.values()):
            disk.append(self.disk.read(at, length))
        return Store(disk)

    def _point(self, key, value, at, length):
        if value is None:
            self.index.pop(key, None)
        else:
            self.index[key] = at, length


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
