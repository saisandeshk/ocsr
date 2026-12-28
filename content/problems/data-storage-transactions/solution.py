from collections.abc import Hashable, Iterator
from contextlib import contextmanager

ABSENT = object()


class Store:
    """Keys and values, with changes that can be taken back."""

    def __init__(self):
        """An empty store."""
        self.values: dict[Hashable, object] = {}
        # (key, its value before the change), for all changes since the outermost start
        self.before: list[tuple] = []
        self.depth = 0

    def read(self, key: Hashable) -> object:
        """The value of the key, or a KeyError."""
        return self.values[key]

    def write(self, key: Hashable, value: object) -> None:
        """Sets the value of the key, whether it is new or not."""
        if self.depth:
            self.before.append((key, self.values.get(key, ABSENT)))
        self.values[key] = value

    def delete(self, key: Hashable) -> None:
        """Removes the key, or a KeyError if it is not there."""
        value = self.values.pop(key)
        if self.depth:
            self.before.append((key, value))

    @contextmanager
    def transaction(self) -> Iterator[None]:
        """`with store.transaction():` keeps all changes of the block,
        or none if an error leaves it."""
        start = len(self.before)
        self.depth += 1
        try:
            yield
        except BaseException:
            while len(self.before) > start:
                key, value = self.before.pop()
                if value is ABSENT:
                    del self.values[key]
                else:
                    self.values[key] = value
            raise
        finally:
            self.depth -= 1
            if not self.depth:
                self.before.clear()
