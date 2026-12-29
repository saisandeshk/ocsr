import hashlib
from collections.abc import Callable


class Tree:
    """Entries in 2**depth buckets, and hashes over them up to a single root."""

    def __init__(self, depth: int):
        ...

    def put(self, key: str, value: object) -> None:
        """Stores or replaces an entry."""
        ...

    def remove(self, key: str) -> None:
        """Takes an entry out, or raises KeyError."""
        ...

    def hash(self, node: int) -> int:
        """The hash of everything below the node."""
        ...


def differences(tree: Tree, ask: Callable[[list[int]], list[int]]) -> list[int]:
    """The buckets that differ from those of the tree on the other side."""
    ...


# Ready to use:


def digest(*parts: object) -> int:
    """A hash with 64 bits."""
    data = "\0".join(map(repr, parts)).encode()
    return int.from_bytes(hashlib.blake2b(data, digest_size=8).digest())


def bucket(key: str, depth: int) -> int:
    """The number of the bucket of a key, from 0 to 2**depth - 1."""
    return digest(key) % 2**depth
