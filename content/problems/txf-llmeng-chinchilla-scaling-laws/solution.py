import math


def tokens_for(N: float, target: float) -> float:
    """How many tokens a model with N weights has to read to reach this loss,
    or infinity if it never does."""
    left = target - 1.69 - 406.4 / N**0.34
    return (410.7 / left) ** (1 / 0.28) if left > 0 else math.inf


def cheapest_size(target: float, used: float, sizes: list[float]) -> float:
    """The size that reaches the loss with the fewest operations for training
    and for writing `used` tokens."""
    cost = lambda N: 6 * N * tokens_for(N, target) + 2 * N * used
    best = min(sizes, key=cost)
    if math.isinf(cost(best)):
        raise ValueError(f"no size reaches a loss of {target}")
    return best
