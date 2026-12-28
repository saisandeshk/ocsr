import math


def tokens_for(N: float, target: float) -> float:
    """How many tokens a model with N weights has to read to reach this loss,
    or infinity if it never does."""
    ...


def cheapest_size(target: float, used: float, sizes: list[float]) -> float:
    """The size that reaches the loss with the fewest operations for training
    and for writing `used` tokens."""
    ...
