from collections import defaultdict
from itertools import combinations

Sets = list[frozenset[int]]


def is_topology(n: int, opens: Sets) -> bool:
    """Whether the collection has the three properties of a topology."""
    known = set(opens)
    if frozenset() not in known or frozenset(range(n)) not in known:
        return False
    return all(a | b in known and a & b in known for a, b in combinations(known, 2))


def is_continuous(f: list[int], opens: Sets, targets: Sets) -> bool:
    """Whether the preimage of each open set is open."""
    before = [frozenset(x for x, y in enumerate(f) if y in t) for t in targets]
    return set(before) <= set(opens)


def pieces(n: int, opens: Sets) -> list[set[int]]:
    """The connected pieces: points that no cut separates."""
    known, whole = set(opens), frozenset(range(n))
    cuts = [s for s in known if whole - s in known]
    together = defaultdict(set)
    for x in range(n):
        together[tuple(x in s for s in cuts)].add(x)
    return list(together.values())
