class Routes:
    """The table of a router: from a prefix to the next station."""

    def __init__(self):
        ...

    def add(self, prefix: str, hop: str) -> None:
        """Stores or replaces the station for a prefix like 10.1.0.0/16."""
        ...

    def remove(self, prefix: str) -> None:
        """Takes the entry of the prefix out, or raises KeyError."""
        ...

    def find(self, address: str) -> str | None:
        """The station of the longest prefix that contains the address, or None."""
        ...


# Ready to use:


def bits(address: str) -> int:
    """The number with 32 bits behind an address like 10.1.7.9."""
    a, b, c, d = map(int, address.split("."))
    return a << 24 | b << 16 | c << 8 | d
