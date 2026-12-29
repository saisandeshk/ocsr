import itertools
import random
from collections.abc import Callable, Sequence

Polynomial = Callable[[Sequence[int]], int]


def message(
    g: Polynomial, n: int, fixed: list[int], degree: int, p: int
) -> list[int]:
    """What an honest prover sends next: for X = 0 … degree, the sum of g over all zeros
    and ones for the variables after X, modulo p. Those before X are `fixed`."""
    rest = list(itertools.product([0, 1], repeat=n - len(fixed) - 1))
    return [sum(g([*fixed, x, *bits]) for bits in rest) % p for x in range(degree + 1)]


def verify(
    claim: int,
    g: Polynomial,
    n: int,
    degree: int,
    p: int,
    prover: Callable[[list[int]], list[int]],
    rng: random.Random,
) -> bool:
    """Whether the prover can defend its claim: the sum of g over all zeros and ones."""
    fixed: list[int] = []
    for _ in range(n):
        values = prover(list(fixed))
        if len(values) != degree + 1 or (values[0] + values[1] - claim) % p:
            return False
        fixed.append(rng.randrange(p))
        claim = value_at(values, fixed[-1], p)
    return (g(fixed) - claim) % p == 0


# Ready to use:


def value_at(values: Sequence[int], x: int, p: int) -> int:
    """The polynomial with these values at 0, 1, 2 …, at the point x, modulo p."""
    total = 0
    for i, y in enumerate(values):
        above = below = 1
        for j in range(len(values)):
            if j != i:
                above = above * (x - j) % p
                below = below * (i - j) % p
        total += y * above * pow(below, -1, p)
    return total % p


def count_polynomial(clauses: list[tuple[int, ...]], p: int) -> tuple[Polynomial, int]:
    """(g, degree): g(x) is 1 modulo p if the zeros and ones x fulfill every clause, and
    0 if not. The literal 3 says "x[2] is 1", and -3 says "x[2] is 0"."""

    def g(x: Sequence[int]) -> int:
        result = 1
        for clause in clauses:
            wrong = 1
            for v in clause:
                wrong = wrong * (1 - x[v - 1] if v > 0 else x[-v - 1]) % p
            result = result * (1 - wrong) % p
        return result

    uses = [abs(v) for clause in clauses for v in clause]
    return g, max(map(uses.count, uses))
