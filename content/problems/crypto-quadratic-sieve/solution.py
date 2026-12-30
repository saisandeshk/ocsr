from math import gcd, isqrt, prod

import numpy as np


def smooth(n: int, primes: list[int], start: int, length: int) -> list[int]:
    xs = range(start, start + length)
    rest = np.array([x * x - n for x in xs], dtype=object)
    for p in primes:
        power, roots = p, [r for r in range(p) if (r * r - n) % p == 0]
        while roots and power <= xs[-1] ** 2 - n:
            for r in roots:
                rest[(r - start) % power :: power] //= p
            lifted = [s for r in roots for s in range(r, power * p, power)]
            power *= p
            roots = [s for s in lifted if (s * s - n) % power == 0]
    return [start + int(i) for i in np.flatnonzero(rest == 1)]


def even_subsets(rows: list[list[int]]) -> list[list[int]]:
    known: dict[int, tuple[int, int]] = {}
    subsets = []
    for i, row in enumerate(rows):
        odd = sum(1 << j for j, exponent in enumerate(row) if exponent % 2)
        used = 1 << i
        while odd and odd.bit_length() in known:
            other_odd, other_used = known[odd.bit_length()]
            odd ^= other_odd
            used ^= other_used
        if odd:
            known[odd.bit_length()] = odd, used
        else:
            subsets.append([j for j in range(i + 1) if used >> j & 1])
    return subsets


def exponents(value: int, primes: list[int]) -> list[int]:
    """returns: how often each of the primes divides value"""
    row = []
    for p in primes:
        row.append(0)
        while value % p == 0:
            value //= p
            row[-1] += 1
    return row


def factor(n: int, bound: int) -> tuple[int, int]:
    small = [
        p for p in range(2, bound + 1) if all(p % q for q in range(2, isqrt(p) + 1))
    ]
    primes = [p for p in small if any((r * r - n) % p == 0 for r in range(p))]
    xs, start, length = [], isqrt(n) + 1, 100_000
    while True:
        xs += smooth(n, primes, start, length)
        start += length
        if len(xs) <= len(primes):
            continue
        rows = [exponents(x * x - n, primes) for x in xs]
        for subset in even_subsets(rows):
            total = [sum(column) // 2 for column in zip(*(rows[i] for i in subset))]
            y = prod(p**e for p, e in zip(primes, total))
            p = gcd(prod(xs[i] for i in subset) - y, n)
            if 1 < p < n:
                return min(p, n // p), max(p, n // p)
