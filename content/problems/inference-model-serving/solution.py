from collections import deque


def assign_requests(
    requests: list[tuple[float, float]], servers: int, policy: str
) -> tuple[list[int], list[float]]:
    """The server and the end of every request (arrival, duration),
    which are sorted by arrival."""
    if policy not in ("round_robin", "least_requests", "earliest_free"):
        raise ValueError(f"unknown policy {policy!r}")
    free = [0.0] * servers
    open_until = [deque() for _ in range(servers)]
    chosen, finishes = [], []
    for i, (arrival, duration) in enumerate(requests):
        for ends in open_until:
            while ends and ends[0] <= arrival:
                ends.popleft()
        if policy == "round_robin":
            server = i % servers
        elif policy == "least_requests":
            server = min(range(servers), key=lambda s: len(open_until[s]))
        else:
            server = min(range(servers), key=lambda s: max(free[s], arrival))
        free[server] = max(arrival, free[server]) + duration
        open_until[server].append(free[server])
        chosen.append(server)
        finishes.append(free[server])
    return chosen, finishes


def mean_latency(requests: list[tuple[float, float]], finishes: list[float]) -> float:
    """The mean time from arrival to end."""
    if not requests:
        return 0.0
    return sum(
        finish - arrival for (arrival, _), finish in zip(requests, finishes)
    ) / len(requests)
