import math
from bisect import bisect_right

import numpy as np


def count(requests: list[float], changes: list[float], ttl: float) -> tuple[int, int]:
    """How many requests were misses, and how many got a stale answer."""
    ...


def hit_rate(rate: float, ttl: float) -> float:
    """The expected share of requests that are answered from the copy."""
    ...


def stale_share(rate: float, changes: float, ttl: float) -> float:
    """The expected share of requests that get a stale answer."""
    ...


def longest_ttl(rate: float, changes: float, limit: float) -> float:
    """The longest time to live with at most this share of stale answers."""
    ...
