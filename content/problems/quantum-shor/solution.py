import math
from fractions import Fraction

import numpy as np


def distribution(a: int, N: int, t: int) -> np.ndarray:
    """(2**t,): the probability of each result y, after the Fourier transform over the
    exponents of a modulo N."""
    values = np.array([pow(a, x, N) for x in range(2**t)])
    parts = (np.fft.fft(values == v) / 2**t for v in np.unique(values))
    return sum(np.abs(part) ** 2 for part in parts)


def guess_period(y: int, t: int, N: int) -> int:
    """The denominator of the fraction closest to y / 2**t, among those below N."""
    return Fraction(int(y), 2**t).limit_denominator(N - 1).denominator


def factor(N: int, a: int, rng: np.random.Generator) -> tuple[int, int] | None:
    """Two factors of N, the smaller one first, or None if this a does not help."""
    t = (N * N - 1).bit_length()  # the smallest t with 2**t >= N * N
    P = distribution(a, N, t)
    P /= P.sum()
    q = guess_period(rng.choice(len(P), p=P), t, N)
    while pow(a, q, N) != 1:
        q = guess_period(rng.choice(len(P), p=P), t, N)
    while q % 2 == 0 and pow(a, q // 2, N) == 1:
        q //= 2
    b = pow(a, q // 2, N)
    if q % 2 or b == N - 1:
        return None
    low, high = sorted((math.gcd(b - 1, N), math.gcd(b + 1, N)))
    return low, high
