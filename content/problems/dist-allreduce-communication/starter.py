import math


def ring_seconds(P: int, n: float, latency: float, bandwidth: float) -> float:
    """The time to add up n bytes over P cards in a ring."""
    ...


def doubling_seconds(P: int, n: float, latency: float, bandwidth: float) -> float:
    """The time to add up n bytes over P cards by exchanging everything with a partner,
    log2(P) times."""
    ...


def crossover(P: int, latency: float, bandwidth: float) -> float:
    """The number of bytes for which both ways take the same time, or math.inf."""
    ...


def bundled_seconds(
    P: int, sizes: list[float], limit: float, latency: float, bandwidth: float
) -> float:
    """The time to add up all gradients in bundles of at most `limit` bytes,
    each in the faster way."""
    ...
