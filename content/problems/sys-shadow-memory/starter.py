def allow(shadow: bytearray, start: int, n: int) -> None:
    """Marks n bytes from a multiple of 8 on as usable, and what is left of the last
    group of 8 as not usable."""
    ...


def first_bad(shadow: bytearray, start: int, n: int) -> int | None:
    """The first of n addresses from start on that must not be used, or None."""
    ...


class Heap:
    """A heap that notices most of the wrong uses of its blocks."""

    def __init__(self, size: int, quarantine: int):
        """A memory of so many bytes, and how many freed blocks have to wait."""
        ...

    def malloc(self, n: int) -> int:
        """The address of a block with n usable bytes."""
        ...

    def free(self, address: int) -> None:
        """Gives a block back, or raises a Report."""
        ...

    def access(self, address: int, n: int) -> None:
        """Raises a Report if one of these n bytes must not be read or written."""
        ...


# Ready to use:

RED, FREED = 0xFA, 0xFD


class Report(Exception):
    """A mistake that was found: its kind, and the address."""

    def __init__(self, kind: str, address: int):
        super().__init__(f"{kind} at {address}")
        self.kind, self.address = kind, address
