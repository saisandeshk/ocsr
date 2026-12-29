import hashlib
from collections.abc import Callable


class Tree:
    """Entries in 2**depth buckets, and hashes over them up to a single root."""

    def __init__(self, depth: int):
        self.depth = depth
        self.leaves = [0] * 2**depth
        self.entries: dict[str, int] = {}
        self.known: dict[int, int] = {}

    def put(self, key: str, value: object) -> None:
        """Stores or replaces an entry."""
        old, new = self.entries.get(key, 0), digest(key, value)
        self.entries[key] = new
        self._change(key, old ^ new)

    def remove(self, key: str) -> None:
        """Takes an entry out, or raises KeyError."""
        self._change(key, self.entries.pop(key))

    def hash(self, node: int) -> int:
        """The hash of everything below the node."""
        if node >= len(self.leaves):
            return self.leaves[node - len(self.leaves)]
        if node not in self.known:
            left, right = self.hash(2 * node), self.hash(2 * node + 1)
            self.known[node] = digest(left, right)
        return self.known[node]

    def _change(self, key, difference):
        """Changes a bucket and forgets all hashes above it."""
        place = bucket(key, self.depth)
        self.leaves[place] ^= difference
        node = (place + len(self.leaves)) // 2
        while self.known.pop(node, None) is not None:
            node //= 2


def differences(tree: Tree, ask: Callable[[list[int]], list[int]]) -> list[int]:
    """The buckets that differ from those of the tree on the other side."""
    nodes = [1]
    for level in range(tree.depth + 1):
        there = ask(nodes) if nodes else []
        nodes = [n for n, h in zip(nodes, there) if tree.hash(n) != h]
        if level < tree.depth:
            nodes = [child for n in nodes for child in (2 * n, 2 * n + 1)]
    return [n - 2**tree.depth for n in nodes]


# Ready to use:


def digest(*parts: object) -> int:
    """A hash with 64 bits."""
    data = "\0".join(map(repr, parts)).encode()
    return int.from_bytes(hashlib.blake2b(data, digest_size=8).digest())


def bucket(key: str, depth: int) -> int:
    """The number of the bucket of a key, from 0 to 2**depth - 1."""
    return digest(key) % 2**depth
