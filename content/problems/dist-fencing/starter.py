from itertools import count


class Locks:
    """Locks that run out by themselves, each with a number that only grows."""

    def __init__(self, seconds: float):
        ...

    def take(self, name: str, who: str, now: float) -> int | None:
        """A new token if the lock is free, otherwise None."""
        ...

    def renew(self, name: str, token: int, now: float) -> bool:
        """Extends the time if this token still has the lock."""
        ...

    def give_back(self, name: str, token: int, now: float) -> None:
        """Makes the lock free if this token still has it."""
        ...


class Files:
    """A store that refuses writes with a token older than one it has seen."""

    def __init__(self):
        ...

    def write(self, name: str, token: int, text: str) -> bool:
        """Stores the text, unless a larger token was used for this file."""
        ...

    def read(self, name: str) -> str | None:
        """The text of the file, or None."""
        ...
