import math


def lost(updates: list[tuple[float, int, int]], latency: float) -> int:
    """How many updates are overwritten by somebody who has not seen them."""
    ...


def expected(rate: float, servers: int, keys: int, latency: float) -> float:
    """How many updates are lost per second on average."""
    ...


def highest_rate(servers: int, keys: int, latency: float, allowed: float) -> float:
    """The updates per second at which this many are lost per second."""
    ...
