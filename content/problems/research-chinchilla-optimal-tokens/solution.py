import math


def best_split(flops: float) -> tuple[float, float]:
    """The size N and the number of tokens D with the lowest loss for a training
    that costs 6 * N * D = flops."""
    low, high = math.log(1e3), math.log(1e15)
    after = lambda x: loss(math.exp(x), flops / 6 / math.exp(x))
    for _ in range(200):
        a, b = low + (high - low) / 3, high - (high - low) / 3
        low, high = (low, b) if after(a) < after(b) else (a, high)
    N = math.exp((low + high) / 2)
    return N, flops / 6 / N


# Ready to use:


def loss(N: float, D: float) -> float:
    """The loss of a model with N weights after D tokens,
    as measured by Hoffmann and others (2022)."""
    return 1.69 + 406.4 / N**0.34 + 410.7 / D**0.28
