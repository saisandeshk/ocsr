class Database:
    """Pages in memory over a disk, with a log that is written first."""

    def __init__(self, disk: dict[str, int], log: "Log"):
        """A database with nothing in memory yet."""
        self.disk, self.log = disk, log
        self.changed: dict[str, int] = {}  # page -> its value in memory
        self.needs: dict[str, int] = {}  # page -> entries in the log at its last change

    def read(self, page: str) -> int:
        """The current value of a page."""
        return self.changed.get(page, self.disk[page])

    def write(self, tx: str, page: str, value: int) -> None:
        """Changes a page in memory, for this transaction."""
        self.log.append(("change", tx, page, self.read(page), value))
        self.changed[page] = value
        self.needs[page] = len(self.log.entries)

    def commit(self, tx: str) -> None:
        """Ends a transaction. Its changes survive any crash from now on."""
        self.log.append(("commit", tx))
        self.log.flush()

    def evict(self, page: str) -> None:
        """Writes a changed page to the disk and forgets it."""
        if page in self.changed:
            if self.needs[page] > len(self.log.saved):
                self.log.flush()
            self.disk[page] = self.changed.pop(page)


def recover(disk: dict[str, int], saved: list[tuple]) -> None:
    """Brings the disk to what the committed transactions have made, and no other."""
    done = {entry[1] for entry in saved if entry[0] == "commit"}
    changes = [entry for entry in saved if entry[0] == "change"]
    for _, _, page, _, after in changes:
        disk[page] = after
    for _, tx, page, before, _ in reversed(changes):
        if tx not in done:
            disk[page] = before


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
