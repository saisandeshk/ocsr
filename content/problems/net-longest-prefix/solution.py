class Routes:
    """The table of a router: from a prefix to the next station."""

    def __init__(self):
        self.tables: list[dict[int, str]] = [{} for _ in range(33)]

    def add(self, prefix: str, hop: str) -> None:
        """Stores or replaces the station for a prefix like 10.1.0.0/16."""
        length, key = _split(prefix)
        self.tables[length][key] = hop

    def remove(self, prefix: str) -> None:
        """Takes the entry of the prefix out, or raises KeyError."""
        length, key = _split(prefix)
        del self.tables[length][key]

    def find(self, address: str) -> str | None:
        """The station of the longest prefix that contains the address, or None."""
        number = bits(address)
        for length in range(32, -1, -1):
            table = self.tables[length]
            if table and (number >> 32 - length) in table:
                return table[number >> 32 - length]
        return None


def _split(prefix):
    """The length of a prefix, and the number that its first bits make."""
    address, length = prefix.split("/")
    return int(length), bits(address) >> 32 - int(length)


# Ready to use:


def bits(address: str) -> int:
    """The number with 32 bits behind an address like 10.1.7.9."""
    a, b, c, d = map(int, address.split("."))
    return a << 24 | b << 16 | c << 8 | d
