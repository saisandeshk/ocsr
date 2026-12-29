def reachable(terms: list[tuple[int, int]], m: int) -> set[int]:
    """All remainders by m that a sum of terms c * x**k can leave, for whole x.

    terms: a pair (c, k) for each unknown.
    """
    sums = {0}
    for c, k in terms:
        values = {c * pow(x, k, m) for x in range(m)}
        sums = {(s + v) % m for s in sums for v in values}
    return sums


def obstacle(terms: list[tuple[int, int]], n: int, limit: int) -> int | None:
    """The smallest m from 2 to limit that proves that the sum is never n, or None."""
    for m in range(2, limit + 1):
        if n % m not in reachable(terms, m):
            return m
    return None
