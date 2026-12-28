def reciprocal_rank_fusion(rankings: list[list[str]], k: float = 60) -> list[str]:
    """One list from many.

    Each one gives 1 / (k + rank) points to its documents, with ranks from 1.
    """
    ...


def fuse_searches(searches: list[dict[str, float]], k: float = 60) -> list[str]:
    """The fusion of raw results, dicts from names to scores where more is better."""
    ...
