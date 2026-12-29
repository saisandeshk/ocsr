import bisect
import hashlib


class Distinct:
    """Estimates how many different names it was given, from their k smallest places."""

    def __init__(self, k: int):
        """An empty summary that keeps at most k places."""
        self.k = k
        self.kept: list[float] = []  # sorted, no two equal

    def add(self, name: str) -> None:
        """Takes note of a name."""
        u = place(name)
        if len(self.kept) == self.k and u >= self.kept[-1]:
            return
        i = bisect.bisect_left(self.kept, u)
        if i == len(self.kept) or self.kept[i] != u:
            self.kept.insert(i, u)
            del self.kept[self.k :]

    def count(self) -> float:
        """How many different names there were, about."""
        if len(self.kept) < self.k:
            return float(len(self.kept))
        return (self.k - 1) / self.kept[-1]

    def merge(self, other: "Distinct") -> "Distinct":
        """A new summary, as if it had been given the names of both."""
        both = Distinct(self.k)
        both.kept = sorted({*self.kept, *other.kept})[: self.k]
        return both

    def overlap(self, other: "Distinct") -> float:
        """Which share of all different names was given to both, about."""
        sample = self.merge(other).kept
        twice = set(self.kept) & set(other.kept) & set(sample)
        return len(twice) / len(sample) if sample else 0.0


# Ready to use:


def place(name: str) -> float:
    """Where a name stands between 0 and 1: as good as random, but always the same."""
    digest = hashlib.blake2b(name.encode(), digest_size=8).digest()
    return int.from_bytes(digest, "big") / 2**64
