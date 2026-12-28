from collections import deque


def assign_requests(
    requests: list[tuple[float, float]], servers: int, policy: str
) -> tuple[list[int], list[float]]:
    """The server and the end of every request (arrival, duration),
    which are sorted by arrival."""
    ...


def mean_latency(requests: list[tuple[float, float]], finishes: list[float]) -> float:
    """The mean time from arrival to end."""
    ...
