from collections.abc import Iterable
from itertools import count


class Table:
    """A table that consists of files, held together by a log in the store."""

    def __init__(self, store: "Store"):
        self.store = store

    def version(self) -> int:
        """The number of the newest version, or -1."""
        return next(v for v in count() if self.store.get(v) is None) - 1

    def files(self, version: int | None = None) -> set[str]:
        """The files of a version, or of the newest one."""
        found: set[str] = set()
        for v in count():
            entry = self.store.get(v)
            if entry is None or (version is not None and v > version):
                return found
            added, removed = entry
            found = (found - removed) | added

    def commit(
        self, base: int, added: Iterable[str], removed: Iterable[str] = ()
    ) -> int:
        """Adds an entry and returns its number, or raises Conflict."""
        entry = frozenset(added), frozenset(removed)
        for v in count(base + 1):
            if self.store.put_new(v, entry):
                return v
            clash = entry[1] & self.store.get(v)[1]
            if clash:
                raise Conflict(min(clash))


# Ready to use:


class Conflict(Exception):
    """Somebody else has removed the same file."""


class Store:
    """A store for objects. Each name can be written once."""

    def __init__(self):
        self._objects = {}

    def put_new(self, name, content) -> bool:
        """Writes if there is nothing under the name. Says whether it has written."""
        if name in self._objects:
            return False
        self._objects[name] = content
        return True

    def get(self, name):
        """The content under the name, or None."""
        return self._objects.get(name)
