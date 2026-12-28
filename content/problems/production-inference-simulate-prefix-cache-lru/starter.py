def lru_hits(requests: list[str], capacity: int) -> int:
    """How many requests find their name in the cache if the least recently used
    one is thrown out."""
    ...


def best_hits(requests: list[str], capacity: int) -> int:
    """How many requests find their name in the cache if the one that is needed again
    the latest is thrown out."""
    ...
