from collections.abc import Hashable, Iterator
from contextlib import contextmanager


class Store:
    """Keys and values, with changes that can be taken back."""

    def __init__(self):
        """An empty store."""
        ...

    def read(self, key: Hashable) -> object:
        """The value of the key, or a KeyError."""
        ...

    def write(self, key: Hashable, value: object) -> None:
        """Sets the value of the key, whether it is new or not."""
        ...

    def delete(self, key: Hashable) -> None:
        """Removes the key, or a KeyError if it is not there."""
        ...

    @contextmanager
    def transaction(self) -> Iterator[None]:
        """`with store.transaction():` keeps all changes of the block,
        or none if an error leaves it."""
        ...
