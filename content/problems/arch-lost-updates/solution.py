import math


def lost(updates: list[tuple[float, int, int]], latency: float) -> int:
    """How many updates are overwritten by somebody who has not seen them."""
    count = 0
    # For each key: the next update, and the next one of a different server than that.
    following: dict[int, tuple] = {}
    for time, server, key in reversed(updates):
        first, second = following.get(key, ((math.inf, None), (math.inf, None)))
        other = second if first[1] == server else first
        count += other[0] - time < latency
        following[key] = (time, server), other
    return count


def expected(rate: float, servers: int, keys: int, latency: float) -> float:
    """How many updates are lost per second on average."""
    others = rate / keys * (servers - 1) / servers
    return -rate * math.expm1(-others * latency)


def highest_rate(servers: int, keys: int, latency: float, allowed: float) -> float:
    """The updates per second at which this many are lost per second."""
    low, high = 0.0, 1.0
    while expected(high, servers, keys, latency) < allowed:
        high *= 2
    for _ in range(100):
        middle = (low + high) / 2
        if expected(middle, servers, keys, latency) < allowed:
            low = middle
        else:
            high = middle
    return high
