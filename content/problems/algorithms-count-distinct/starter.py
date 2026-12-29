import bisect
import hashlib


class Distinct:
    """Estimates how many different names it was given, from their k smallest places."""

    def __init__(self, k: int):
        """An empty summary that keeps at most k places."""
        ...

    def add(self, name: str) -> None:
        """Takes note of a name."""
        ...

    def count(self) -> float:
        """How many different names there were, about."""
        ...

    def merge(self, other: "Distinct") -> "Distinct":
        """A new summary, as if it had been given the names of both."""
        ...

    def overlap(self, other: "Distinct") -> float:
        """Which share of all different names was given to both, about."""
        ...


# Ready to use:


def place(name: str) -> float:
    """Where a name stands between 0 and 1: as good as random, but always the same."""
    digest = hashlib.blake2b(name.encode(), digest_size=8).digest()
    return int.from_bytes(digest, "big") / 2**64
