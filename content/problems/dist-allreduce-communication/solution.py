import math


def ring_seconds(P: int, n: float, latency: float, bandwidth: float) -> float:
    """The time to add up n bytes over P cards in a ring."""
    return 2 * (P - 1) * (latency + n / P / bandwidth)


def doubling_seconds(P: int, n: float, latency: float, bandwidth: float) -> float:
    """The time to add up n bytes over P cards by exchanging everything with a partner,
    log2(P) times."""
    if P & (P - 1):
        raise ValueError(f"{P} is no power of two")
    return (P.bit_length() - 1) * (latency + n / bandwidth)


def crossover(P: int, latency: float, bandwidth: float) -> float:
    """The number of bytes for which both ways take the same time, or math.inf."""
    rounds = P.bit_length() - 1
    slope = rounds - 2 * (P - 1) / P
    return (
        (2 * (P - 1) - rounds) * latency * bandwidth / slope if slope > 0 else math.inf
    )


def bundled_seconds(
    P: int, sizes: list[float], limit: float, latency: float, bandwidth: float
) -> float:
    """The time to add up all gradients in bundles of at most `limit` bytes,
    each in the faster way."""
    bundles = [0.0]
    for size in sizes:
        if bundles[-1] > 0 and bundles[-1] + size > limit:
            bundles.append(0.0)
        bundles[-1] += size
    return sum(
        min(way(P, n, latency, bandwidth) for way in (ring_seconds, doubling_seconds))
        for n in bundles
    )
