import math
from bisect import bisect_right

import numpy as np


def count(requests: list[float], changes: list[float], ttl: float) -> tuple[int, int]:
    """How many requests were misses, and how many got a stale answer."""
    misses = stale = 0
    made = known = -math.inf
    for t in requests:
        latest = bisect_right(changes, t)
        if t < made + ttl:
            stale += latest > known
        else:
            misses += 1
            made, known = t, latest
    return misses, stale


def hit_rate(rate: float, ttl: float) -> float:
    """The expected share of requests that are answered from the copy."""
    return rate * ttl / (1 + rate * ttl)


def stale_share(rate: float, changes: float, ttl: float) -> float:
    """The expected share of requests that get a stale answer."""
    x = changes * ttl
    # The mean probability that a copy is stale, over its whole life.
    mean = x / 2 - x * x / 6 if x < 1e-5 else 1 + math.expm1(-x) / x
    return hit_rate(rate, ttl) * mean


def longest_ttl(rate: float, changes: float, limit: float) -> float:
    """The longest time to live with at most this share of stale answers."""
    low, high = 0.0, 1.0
    while stale_share(rate, changes, high) <= limit:
        low, high = high, 2 * high
    for _ in range(100):
        middle = (low + high) / 2
        if stale_share(rate, changes, middle) <= limit:
            low = middle
        else:
            high = middle
    return low
