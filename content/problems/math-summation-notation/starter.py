from collections.abc import Callable


def sigma(f: Callable[[int], float], low: int, high: int) -> float:
    """The sum of f(k) for k = low, low + 1, ..., high."""
    ...


def pair_sum(x: list) -> float:
    """The sum of x[i] * x[j] over all pairs with i < j, in one pass. x: n numbers."""
    ...
