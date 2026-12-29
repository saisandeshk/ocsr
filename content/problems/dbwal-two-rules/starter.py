class Database:
    """Pages in memory over a disk, with a log that is written first."""

    def __init__(self, disk: dict[str, int], log: "Log"):
        """A database with nothing in memory yet."""
        ...

    def read(self, page: str) -> int:
        """The current value of a page."""
        ...

    def write(self, tx: str, page: str, value: int) -> None:
        """Changes a page in memory, for this transaction."""
        ...

    def commit(self, tx: str) -> None:
        """Ends a transaction. Its changes survive any crash from now on."""
        ...

    def evict(self, page: str) -> None:
        """Writes a changed page to the disk and forgets it."""
        ...


def recover(disk: dict[str, int], saved: list[tuple]) -> None:
    """Brings the disk to what the committed transactions have made, and no other."""
    ...


# Ready to use:


class Log:
    """Entries in memory, of which those in `saved` are on the disk."""

    def __init__(self):
        self.entries: list[tuple] = []
        self.saved: list[tuple] = []

    def append(self, entry: tuple) -> None:
        """Adds an entry in memory."""
        self.entries.append(entry)

    def flush(self) -> None:
        """Brings all entries to the disk."""
        self.saved = list(self.entries)
