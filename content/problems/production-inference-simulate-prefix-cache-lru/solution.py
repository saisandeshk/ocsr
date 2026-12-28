def lru_hits(requests: list[str], capacity: int) -> int:
    """How many requests find their name in the cache if the least recently used
    one is thrown out."""
    cache: dict[str, None] = {}  # the longest unused first
    hits = 0
    for name in requests:
        if name in cache:
            hits += 1
            del cache[name]
        elif len(cache) == capacity:
            del cache[next(iter(cache))]
        cache[name] = None
    return hits


def best_hits(requests: list[str], capacity: int) -> int:
    """How many requests find their name in the cache if the one that is needed again
    the latest is thrown out."""
    cache: set[str] = set()
    hits = 0
    for i, name in enumerate(requests):
        if name in cache:
            hits += 1
            continue
        if len(cache) == capacity:
            rest = requests[i + 1 :]
            cache.remove(
                max(
                    cache,
                    key=lambda other: rest.index(other) if other in rest else len(rest),
                )
            )
        cache.add(name)
    return hits
