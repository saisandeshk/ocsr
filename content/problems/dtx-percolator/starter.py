class Transaction:
    """Reads and writes of one client, which all happen or none does."""

    def __init__(self, store: "Store"):
        """Begins now: it sees what was committed before this moment."""
        ...

    def get(self, key: str) -> object:
        """The value of a key for this transaction, or None."""
        ...

    def set(self, key: str, value: object) -> None:
        """Keeps a new value in mind until the commit."""
        ...

    def prewrite(self) -> None:
        """Puts a lock and the new value on each key. The first key is the primary."""
        ...

    def commit_primary(self) -> int:
        """The moment that decides. Returns the time of the commit."""
        ...

    def commit_rest(self) -> None:
        """Brings all other keys to the state that the primary has."""
        ...

    def commit(self) -> None:
        """All three steps, one after the other."""
        ...


# Ready to use:


class Conflict(Exception):
    """Somebody else was faster. Nothing of this transaction has happened."""


class Store:
    """Three tables, spread over many machines, and a counter that gives out times."""

    def __init__(self):
        self.data: dict[tuple[str, int], object] = {}  # key, start -> value
        self.lock: dict[str, tuple[int, str]] = {}  # key -> start, primary
        self.write: dict[str, dict[int, int]] = {}  # key -> time of commit -> start
        self.time = 0

    def next_time(self) -> int:
        """A time that is greater than all before."""
        self.time += 1
        return self.time
