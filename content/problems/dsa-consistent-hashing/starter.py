import bisect
import hashlib


class Ring:
    """Servers on a circle, each at many places.

    A key belongs to the server that follows it.
    """

    def __init__(self, places: int = 100):
        """An empty circle, on which each server will stand at so many places."""
        ...

    def add(self, server: str) -> None:
        """Puts a server on the circle, if it is not there yet."""
        ...

    def remove(self, server: str) -> None:
        """Takes a server off the circle, if it is there."""
        ...

    def owners(self, key: str, copies: int) -> list[str]:
        """The first `copies` different servers that follow a key,
        the nearest one first."""
        ...


# Ready to use:


def position(text: str) -> int:
    """Where a text stands on the circle: a number from 0 to 2**64 - 1,
    the same in every program."""
    return int.from_bytes(hashlib.md5(text.encode()).digest()[:8], "big")
