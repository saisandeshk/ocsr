from itertools import count


class Locks:
    """Locks that run out by themselves, each with a number that only grows."""

    def __init__(self, seconds: float):
        self.seconds = seconds
        self.numbers = count(1)
        self.owners: dict[str, tuple[int, float]] = {}

    def take(self, name: str, who: str, now: float) -> int | None:
        """A new token if the lock is free, otherwise None."""
        if now < self.owners.get(name, (0, now))[1]:
            return None
        token = next(self.numbers)
        self.owners[name] = token, now + self.seconds
        return token

    def renew(self, name: str, token: int, now: float) -> bool:
        """Extends the time if this token still has the lock."""
        if not self._holds(name, token, now):
            return False
        self.owners[name] = token, now + self.seconds
        return True

    def give_back(self, name: str, token: int, now: float) -> None:
        """Makes the lock free if this token still has it."""
        if self._holds(name, token, now):
            del self.owners[name]

    def _holds(self, name, token, now):
        owner, end = self.owners.get(name, (None, now))
        return owner == token and now < end


class Files:
    """A store that refuses writes with a token older than one it has seen."""

    def __init__(self):
        self.files: dict[str, tuple[int, str]] = {}

    def write(self, name: str, token: int, text: str) -> bool:
        """Stores the text, unless a larger token was used for this file."""
        if token < self.files.get(name, (0, None))[0]:
            return False
        self.files[name] = token, text
        return True

    def read(self, name: str) -> str | None:
        """The text of the file, or None."""
        return self.files.get(name, (0, None))[1]
