from functools import cache

import numpy as np


def multiply(a: int, b: int) -> int:
    product = 0
    while b:
        if b & 1:
            product ^= a
        a <<= 1
        if a & 0x100:
            a ^= 0x11D
        b >>= 1
    return product


def values(pieces: dict[int, np.ndarray], places: range) -> np.ndarray:
    """returns: what the polynomial through these pieces is at the given places"""
    size = len(next(iter(pieces.values())))
    result = np.zeros((len(places), size), dtype=np.uint8)
    for row, x in zip(result, places):
        for j, piece in pieces.items():
            above = below = 1
            for m in pieces:
                if m != j:
                    above, below = multiply(above, x ^ m), multiply(below, j ^ m)
            row ^= scale(divide(above, below), piece)
    return result


def encode(data: np.ndarray, extra: int) -> np.ndarray:
    k = len(data)
    return np.vstack([data, values(dict(enumerate(data)), range(k, k + extra))])


def rebuild(pieces: dict[int, np.ndarray], k: int) -> np.ndarray:
    return values(dict(list(pieces.items())[:k]), range(k))


def correct(word: np.ndarray, k: int) -> np.ndarray:
    n = len(word)
    t = (n - k) // 2
    A, b = [], []
    for x, w in enumerate(word.tolist()):
        powers = [1]
        while len(powers) < k + t:
            powers.append(multiply(powers[-1], x))
        A.append(powers + [multiply(w, power) for power in powers[:t]])
        b.append(multiply(w, powers[t]))
    E = [*solve(A, b)[k + t :], 1]

    def at(x: int) -> int:
        value = 0
        for coefficient in reversed(E):
            value = multiply(value, x) ^ coefficient
        return value

    good = {x: word[x : x + 1] for x in range(n) if at(x)}
    return encode(rebuild(good, k), n - k)[:, 0]


@cache
def table() -> np.ndarray:
    rows = [[multiply(a, b) for b in range(256)] for a in range(256)]
    return np.array(rows, dtype=np.uint8)


def scale(c: int, x: np.ndarray) -> np.ndarray:
    return table()[c][x]


def divide(a: int, b: int) -> int:
    return int(np.flatnonzero(table()[b] == a)[0])


def solve(A: list[list[int]], b: list[int]) -> list[int]:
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
