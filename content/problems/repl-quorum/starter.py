class Store:
    """Values with versions on n nodes, without a leader."""

    def __init__(self, nodes: list["Node"], w: int, r: int):
        ...

    def put(self, key: str, version: int, value: object) -> None:
        """Writes to all nodes, and raises Unavailable if fewer than w have it."""
        ...

    def get(self, key: str) -> tuple[int, object]:
        """The newest of r answers as (version, value). Repairs those that are older."""
        ...

    def deliver(self) -> None:
        """Tries to deliver the writes that did not reach their node."""
        ...


# Ready to use:


class Down(Exception):
    """The node cannot be reached."""


class Unavailable(Exception):
    """Too few nodes have answered."""


class Node:
    """One copy. It keeps the largest version of each key."""

    def __init__(self):
        self.up = True
        self._pairs = {}

    def get(self, key: str) -> tuple[int, object]:
        if not self.up:
            raise Down
        return self._pairs.get(key, (0, None))

    def put(self, key: str, version: int, value: object) -> None:
        if version > self.get(key)[0]:
            self._pairs[key] = version, value
