def reciprocal_rank_fusion(rankings: list[list[str]], k: float = 60) -> list[str]:
    """One list from many.

    Each one gives 1 / (k + rank) points to its documents, with ranks from 1.
    """
    points = {}
    for ranking in rankings:
        for rank, name in enumerate(ranking, start=1):
            points[name] = points.get(name, 0) + 1 / (k + rank)
    return sorted(points, key=lambda name: (-points[name], name))


def fuse_searches(searches: list[dict[str, float]], k: float = 60) -> list[str]:
    """The fusion of raw results, dicts from names to scores where more is better."""
    return reciprocal_rank_fusion(
        [sorted(found, key=lambda name: (-found[name], name)) for found in searches], k
    )
