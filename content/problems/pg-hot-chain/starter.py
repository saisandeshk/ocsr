from typing import NamedTuple


class Page:
    """Versions of rows in numbered slots. Indexes only know the first of each chain."""

    def __init__(self, room: int):
        ...

    def insert(self, value: object, now: int) -> int | None:
        """Stores a new row and returns its slot, or None if there is no room."""
        ...

    def read(self, root: int, t: int) -> object:
        """What a reader at time t sees of the row, or None."""
        ...

    def update(self, root: int, value: object, now: int, oldest: int) -> bool:
        """Adds a version. Returns False if there is no room, even after clearing."""
        ...

    def delete(self, root: int, now: int) -> None:
        """Ends the newest version of the row."""
        ...

    def prune(self, oldest: int) -> None:
        """Clears the versions that no reader from `oldest` on can see."""
        ...


# Ready to use:

FREE, DEAD = "free", "dead"


class Row(NamedTuple):
    """A version, valid from `since` until just before `until`."""

    value: object
    since: int
    until: int | None = None
    next: int | None = None


class Redirect(NamedTuple):
    """Nothing here: go on at slot `to`."""

    to: int
