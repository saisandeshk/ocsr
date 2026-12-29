def reachable(terms: list[tuple[int, int]], m: int) -> set[int]:
    """All remainders by m that a sum of terms c * x**k can leave, for whole x.

    terms: a pair (c, k) for each unknown.
    """
    ...


def obstacle(terms: list[tuple[int, int]], n: int, limit: int) -> int | None:
    """The smallest m from 2 to limit that proves that the sum is never n, or None."""
    ...
