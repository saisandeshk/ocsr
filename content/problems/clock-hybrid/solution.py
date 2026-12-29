from collections.abc import Callable


class Clock:
    """Gives out stamps that respect cause and effect and stay near the real time."""

    def __init__(self, read: Callable[[], int], limit: int):
        self.read = read
        self.limit = limit
        self.last = (0, -1)

    def now(self) -> tuple[int, int]:
        """The stamp of an event on this machine."""
        time, count = self.last
        self.last = max((self.read(), 0), (time, count + 1))
        return self.last

    def seen(self, stamp: tuple[int, int]) -> tuple[int, int]:
        """The stamp of the arrival of a message with the given stamp."""
        wall = self.read()
        if stamp[0] > wall + self.limit:
            raise ValueError(f"{stamp} is too far ahead of {wall}")
        time, count = max(self.last, stamp)
        self.last = max((wall, 0), (time, count + 1))
        return self.last
