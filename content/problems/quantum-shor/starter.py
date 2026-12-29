import math
from fractions import Fraction

import numpy as np


def distribution(a: int, N: int, t: int) -> np.ndarray:
    """(2**t,): the probability of each result y, after the Fourier transform over the
    exponents of a modulo N."""
    ...


def guess_period(y: int, t: int, N: int) -> int:
    """The denominator of the fraction closest to y / 2**t, among those below N."""
    ...


def factor(N: int, a: int, rng: np.random.Generator) -> tuple[int, int] | None:
    """Two factors of N, the smaller one first, or None if this a does not help."""
    ...
