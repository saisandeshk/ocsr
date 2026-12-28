import math


def best_split(flops: float) -> tuple[float, float]:
    """The size N and the number of tokens D with the lowest loss for a training
    that costs 6 * N * D = flops."""
    ...


# Ready to use:


def loss(N: float, D: float) -> float:
    """The loss of a model with N weights after D tokens,
    as measured by Hoffmann and others (2022)."""
    return 1.69 + 406.4 / N**0.34 + 410.7 / D**0.28
