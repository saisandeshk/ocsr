from bisect import bisect_left


def merge(new: list[tuple], old: list[tuple], last: bool) -> list[tuple]:
    """One sorted run of two. The entries of `new` count, and with `last` those that
    say "deleted" are left out."""
    ...


class Tree:
    """Changes in memory, and below them sorted runs that become larger."""

    def __init__(self, limit: int, grow: int):
        """An empty tree. The memory holds `limit` keys, and each level `grow` times as
        many as the one above."""
        ...

    def put(self, key, value) -> None:
        """Gives the key a value."""
        ...

    def delete(self, key) -> None:
        """Removes the key."""
        ...

    def get(self, key):
        """The newest value of the key, or None."""
        ...
