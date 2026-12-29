import numpy as np


def transform(a: np.ndarray, w: int, p: int) -> np.ndarray:
    """
    a: shape (n,), int64, from 0 to p - 1, n a power of 2
    w: a number whose n-th power is 1 modulo p, and no smaller one
    returns: shape (n,), the sums of a[j] * w^(jk) modulo p for each k
    """
    ...


def convolve_mod(a: np.ndarray, b: np.ndarray, p: int) -> np.ndarray:
    """
    a, b: shapes (m,) and (n,), int64, from 0 to p - 1. p is one of PRIMES
    returns: shape (m + n - 1,), the convolution modulo p
    """
    ...


def convolve(a: list[int], b: list[int]) -> list[int]:
    """returns: the exact convolution, m + n - 1 integers"""
    ...


def multiply(x: str, y: str) -> str:
    """returns: the product of two numbers that are given as strings of digits"""
    ...


# Ready to use:

PRIMES = [998_244_353, 167_772_161, 469_762_049]
