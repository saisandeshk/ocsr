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
    ...
