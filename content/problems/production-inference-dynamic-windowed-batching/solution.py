import math
from collections.abc import Callable


def serve(
    arrivals: list[float],
    max_batch: int,
    max_wait: float,
    seconds: Callable[[int], float],
) -> list[tuple[float, float, int]]:
    """The batches of a server with one GPU, as (start, end, size).

    arrivals: when the requests come, in order.
    max_wait: how long the first request of a batch waits for others.
    seconds: how long a batch of a given size takes.
    """
    batches, free, first = [], 0.0, 0
    while first < len(arrivals):
        last = first + max_batch - 1
        full = arrivals[last] if last < len(arrivals) else math.inf
        start = max(free, min(full, arrivals[first] + max_wait))
        end = first
        while (
            end < len(arrivals) and end - first < max_batch and arrivals[end] <= start
        ):
            end += 1
        free = start + seconds(end - first)
        batches.append((start, free, end - first))
        first = end
    return batches
