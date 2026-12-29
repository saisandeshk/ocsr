from collections.abc import Hashable


def bucket(count: int) -> int:
    """The class of a count: 1, 2, 3, 4, 8, 16, 32 or 128."""
    ...


def features(trace: list[Hashable]) -> set[tuple]:
    """(before, after, bucket) for each edge that a run has taken."""
    ...


def interesting(traces: list[list[Hashable]]) -> list[int]:
    """The positions of the traces with a feature that none had before."""
    ...
