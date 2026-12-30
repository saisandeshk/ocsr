from math import gcd, isqrt, prod

import numpy as np


def smooth(n: int, primes: list[int], start: int, length: int) -> list[int]:
    """
    primes: prime numbers in ascending order
    returns: the x from start to start + length - 1, in ascending order, for which
    x * x - n is a product of these primes
    """
    ...


def even_subsets(rows: list[list[int]]) -> list[list[int]]:
    """
    rows: m rows of n exponents
    returns: lists of row numbers. The rows of each list have an even sum in each column
    """
    ...


def factor(n: int, bound: int) -> tuple[int, int]:
    """
    n: a product of two different odd primes. bound: the largest prime to sieve with
    returns: the two primes, the smaller one first
    """
    ...
