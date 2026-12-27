from collections.abc import Callable


def sigma(f: Callable[[int], float], low: int, high: int) -> float:
    """The sum of f(k) for k = low, low + 1, ..., high."""
    return sum(f(k) for k in range(low, high + 1))


def pair_sum(x: list) -> float:
    """The sum of x[i] * x[j] over all pairs with i < j, in one pass. x: n numbers."""
    pairs = before = 0
    for number in x:
        pairs += before * number
        before += number
    return pairs
