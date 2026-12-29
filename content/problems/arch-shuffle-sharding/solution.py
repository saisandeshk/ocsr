import random
from math import comb


def workers_of(customer: str, n: int, k: int) -> list[int]:
    """The workers of a customer, always the same ones."""
    return sorted(random.Random(customer).sample(range(n), k))


def affected(n: int, k: int, needed: int, bad: int) -> float:
    """How likely it is that a customer has too few workers left."""
    dead = {0: 1.0}
    for _ in range(bad):
        after = dict.fromkeys(range(n + 1), 0.0)
        for d, chance in dead.items():
            for new, share in enumerate(_drawn(n, n - d, k)):
                after[d + new] += chance * share
        dead = {d: chance for d, chance in after.items() if chance}
    return sum(
        chance * share
        for d, chance in dead.items()
        for hit, share in enumerate(_drawn(n, d, k))
        if k - hit < needed
    )


def _drawn(n, marked, k):
    """How likely it is that 0, 1, 2, ... of k workers are among the marked ones."""
    ways = [
        comb(marked, i) * comb(n - marked, k - i) for i in range(min(k, marked) + 1)
    ]
    return [w / comb(n, k) for w in ways]
