from collections.abc import Iterable
from itertools import count


class Table:
    """A table that consists of files, held together by a log in the store."""

    def __init__(self, store: "Store"):
        ...

    def version(self) -> int:
        """The number of the newest version, or -1."""
        ...

    def files(self, version: int | None = None) -> set[str]:
        """The files of a version, or of the newest one."""
        ...

    def commit(
        self, base: int, added: Iterable[str], removed: Iterable[str] = ()
    ) -> int:
        """Adds an entry and returns its number, or raises Conflict."""
        ...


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
