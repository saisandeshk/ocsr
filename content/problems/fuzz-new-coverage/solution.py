from collections import Counter
from collections.abc import Hashable
from itertools import pairwise

CLASSES = (1, 2, 3, 4, 8, 16, 32, 128)


def bucket(count: int) -> int:
    """The class of a count: 1, 2, 3, 4, 8, 16, 32 or 128."""
    return max(c for c in CLASSES if c <= count)


def features(trace: list[Hashable]) -> set[tuple]:
    """(before, after, bucket) for each edge that a run has taken."""
    edges = Counter(pairwise([None, *trace]))
    return {(before, after, bucket(n)) for (before, after), n in edges.items()}


def interesting(traces: list[list[Hashable]]) -> list[int]:
    """The positions of the traces with a feature that none had before."""
    seen, kept = set(), []
    for i, trace in enumerate(traces):
        found = features(trace)
        if not found <= seen:
            kept.append(i)
            seen |= found
    return kept
