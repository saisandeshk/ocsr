from collections.abc import Callable


class Clock:
    """Gives out stamps that respect cause and effect and stay near the real time."""

    def __init__(self, read: Callable[[], int], limit: int):
        ...

    def now(self) -> tuple[int, int]:
        """The stamp of an event on this machine."""
        ...

    def seen(self, stamp: tuple[int, int]) -> tuple[int, int]:
        """The stamp of the arrival of a message with the given stamp."""
        ...
