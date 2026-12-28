from collections.abc import Collection, Hashable


def precision_at_k(
    ranked: list[Hashable], relevant: Collection[Hashable], k: int
) -> float:
    """The share of the first k places that hold something relevant."""
    ...


def recall_at_k(
    ranked: list[Hashable], relevant: Collection[Hashable], k: int
) -> float:
    """The share of everything relevant that is among the first k places."""
    ...
