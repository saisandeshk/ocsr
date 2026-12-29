class Transaction:
    """Reads and writes of one client, which all happen or none does."""

    def __init__(self, store: "Store"):
        """Begins now: it sees what was committed before this moment."""
        self.store = store
        self.start = store.next_time()
        self.writes: dict[str, object] = {}

    def get(self, key: str) -> object:
        """The value of a key for this transaction, or None."""
        if key in self.writes:
            return self.writes[key]
        if key in self.store.lock and self.store.lock[key][0] < self.start:
            settle(self.store, key)
        commits = self.store.write.get(key, {})
        seen = [time for time in commits if time < self.start]
        return self.store.data[key, commits[max(seen)]] if seen else None

    def set(self, key: str, value: object) -> None:
        """Keeps a new value in mind until the commit."""
        self.writes[key] = value

    def prewrite(self) -> None:
        """Puts a lock and the new value on each key. The first key is the primary."""
        primary = next(iter(self.writes))
        for key, value in self.writes.items():
            if key in self.store.lock:
                settle(self.store, key)
            if max(self.store.write.get(key, {}), default=0) > self.start:
                for other in self.writes:
                    self._unlock(other)
                raise Conflict(key)
            self.store.data[key, self.start] = value
            self.store.lock[key] = self.start, primary

    def commit_primary(self) -> int:
        """The moment that decides. Returns the time of the commit."""
        primary = next(iter(self.writes))
        if self.store.lock.get(primary) != (self.start, primary):
            for key in self.writes:
                self._unlock(key)
            raise Conflict(primary)
        time = self.store.next_time()
        self.store.write.setdefault(primary, {})[time] = self.start
        del self.store.lock[primary]
        return time

    def commit_rest(self) -> None:
        """Brings all other keys to the state that the primary has."""
        for key in self.writes:
            if self.store.lock.get(key, (0, ""))[0] == self.start:
                settle(self.store, key)

    def commit(self) -> None:
        """All three steps, one after the other."""
        if self.writes:
            self.prewrite()
            self.commit_primary()
            self.commit_rest()

    def _unlock(self, key: str) -> None:
        if self.store.lock.get(key, (0, ""))[0] == self.start:
            del self.store.lock[key]
            del self.store.data[key, self.start]


def settle(store: "Store", key: str) -> None:
    """Ends the lock on a key, as the primary of its transaction says.

    If the primary is committed, so is this key now. If not, the transaction is over.
    """
    start, primary = store.lock[key]
    commits = store.write.get(primary, {})
    time = next((t for t, begun in commits.items() if begun == start), None)
    if time is not None:
        store.write.setdefault(key, {})[time] = start
        del store.lock[key]
        return
    for locked in {key, primary}:
        if store.lock.get(locked) == (start, primary):
            del store.lock[locked]
            del store.data[locked, start]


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
