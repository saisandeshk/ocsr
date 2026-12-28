from collections.abc import Collection, Hashable


def _hits(ranked: list[Hashable], relevant: set[Hashable], k: int) -> int:
    return sum(item in relevant for item in ranked[: max(k, 0)])


def precision_at_k(
    ranked: list[Hashable], relevant: Collection[Hashable], k: int
) -> float:
    """The share of the first k places that hold something relevant."""
    return _hits(ranked, set(relevant), k) / k if k > 0 else 0.0


def recall_at_k(
    ranked: list[Hashable], relevant: Collection[Hashable], k: int
) -> float:
    """The share of everything relevant that is among the first k places."""
    wanted = set(relevant)
    return _hits(ranked, wanted, k) / len(wanted) if wanted else 0.0
