from functools import cache

import numpy as np


def multiply(a: int, b: int) -> int:
    """returns: the product of two bytes in the field with 256 elements"""
    ...


def encode(data: np.ndarray, extra: int) -> np.ndarray:
    """
    data: shape (k, size), uint8
    returns: shape (k + extra, size), the data and the additional pieces
    """
    ...


def rebuild(pieces: dict[int, np.ndarray], k: int) -> np.ndarray:
    """
    pieces: the number of a piece and its bytes, (size,), for k pieces or more
    returns: shape (k, size), the data
    """
    ...


def correct(word: np.ndarray, k: int) -> np.ndarray:
    """
    word: shape (n,), one byte of each piece, at most (n - k) // 2 of them wrong
    returns: shape (n,), the right bytes
    """
    ...


# Ready to use:


@cache
def table() -> np.ndarray:
    """returns: shape (256, 256), all products"""
    rows = [[multiply(a, b) for b in range(256)] for a in range(256)]
    return np.array(rows, dtype=np.uint8)


def scale(c: int, x: np.ndarray) -> np.ndarray:
    """returns: all bytes of x, multiplied by c"""
    return table()[c][x]


def divide(a: int, b: int) -> int:
    """returns: the q with multiply(q, b) = a, for a b that is not 0"""
    return int(np.flatnonzero(table()[b] == a)[0])


def solve(A: list[list[int]], b: list[int]) -> list[int]:
    """returns: an x with A x = b in the field, for equations that have a solution"""
    rows = [np.array([*row, right], dtype=np.uint8) for row, right in zip(A, b)]
    x, places = [0] * len(A[0]), []
    for column in range(len(x)):
        lead = next((row for row in rows if row[column]), None)
        if lead is not None:
            rows = [row for row in rows if row is not lead]
            lead = scale(divide(1, int(lead[column])), lead)
            rows = [row ^ scale(int(row[column]), lead) for row in rows]
            places.append((column, lead))
    for column, lead in reversed(places):
        value = int(lead[-1])
        for i in range(column + 1, len(x)):
            value ^= multiply(int(lead[i]), x[i])
        x[column] = value
    return x
