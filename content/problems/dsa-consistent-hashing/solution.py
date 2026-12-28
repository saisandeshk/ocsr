import bisect
import hashlib


class Ring:
    """Servers on a circle, each at many places.

    A key belongs to the server that follows it.
    """

    def __init__(self, places: int = 100):
        """An empty circle, on which each server will stand at so many places."""
        self.places = places
        self.servers: set[str] = set()
        self.circle: list[tuple[int, str]] = []  # (position, server), sorted

    def add(self, server: str) -> None:
        """Puts a server on the circle, if it is not there yet."""
        if server in self.servers:
            return
        self.servers.add(server)
        for i in range(self.places):
            bisect.insort(self.circle, (position(f"{server}#{i}"), server))

    def remove(self, server: str) -> None:
        """Takes a server off the circle, if it is there."""
        self.servers.discard(server)
        self.circle = [place for place in self.circle if place[1] != server]

    def owners(self, key: str, copies: int) -> list[str]:
        """The first `copies` different servers that follow a key,
        the nearest one first."""
        found: list[str] = []
        start = bisect.bisect_left(self.circle, (position(key), ""))
        for step in range(len(self.circle)):
            server = self.circle[(start + step) % len(self.circle)][1]
            if server not in found:
                found.append(server)
            if len(found) == copies:
                break
        return found


# Ready to use:


def position(text: str) -> int:
    """Where a text stands on the circle: a number from 0 to 2**64 - 1,
    the same in every program."""
    return int.from_bytes(hashlib.md5(text.encode()).digest()[:8], "big")
