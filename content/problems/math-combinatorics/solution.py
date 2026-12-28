def all_different(n: int, k: int) -> float:
    """The probability that k values, each drawn from all n, are all different."""
    p = 1.0
    for taken in range(min(k, n + 1)):
        p *= (n - taken) / n
    return p


def how_many(n: int, chance: float) -> int:
    """The smallest number of values out of n for which a pair has at least
    this probability."""
    k, p = 1, 1.0
    while 1 - p < chance:
        p *= (n - k) / n
        k += 1
    return k
