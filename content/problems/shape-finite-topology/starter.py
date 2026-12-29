Sets = list[frozenset[int]]


def is_topology(n: int, opens: Sets) -> bool:
    """Whether the collection has the three properties of a topology."""
    ...


def is_continuous(f: list[int], opens: Sets, targets: Sets) -> bool:
    """Whether the preimage of each open set is open."""
    ...


def pieces(n: int, opens: Sets) -> list[set[int]]:
    """The connected pieces: points that no cut separates."""
    ...
