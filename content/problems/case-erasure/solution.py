from math import comb

import numpy as np


def encode(data: bytes, k: int, n: int) -> list[bytes]:
    """n pieces, any k of which are enough. The first k are the data itself."""
    size = -(-len(data) // k)
    padded = np.frombuffer(data.ljust(size * k, b"\0"), np.uint8).reshape(k, size)
    known = dict(enumerate(padded))
    return [(known[x] if x < k else _value_at(x, known)).tobytes() for x in range(n)]


def decode(pieces: dict[int, bytes], k: int, length: int) -> bytes:
    """The data, from at least k pieces with their numbers."""
    if len(pieces) < k:
        raise ValueError(f"{len(pieces)} pieces are not enough")
    known = {i: np.frombuffer(pieces[i], np.uint8) for i in sorted(pieces)[:k]}
    parts = [known[x] if x in known else _value_at(x, known) for x in range(k)]
    return b"".join(part.tobytes() for part in parts)[:length]


def loss(n: int, k: int, p: float) -> float:
    """How likely it is that fewer than k of n pieces are left."""
    return sum(comb(n, left) * (1 - p) ** left * p ** (n - left) for left in range(k))


def _value_at(x, known):
    """The value of the polynomial at x, from its values at the known places."""
    total = np.zeros_like(next(iter(known.values())))
    for i, values in known.items():
        factor = 1
        for j in known:
            if j != i:
                factor = times(factor, times(x ^ j, inverse(i ^ j)))
        total ^= times(factor, values)
    return total


# Ready to use:

_POWERS = np.zeros(510, np.uint8)
_LOGS = np.zeros(256, np.int64)
_value = 1
for _i in range(255):
    _POWERS[_i] = _POWERS[_i + 255] = _value
    _LOGS[_value] = _i
    _value = 2 * _value ^ (0x11D if _value >= 128 else 0)


def times(a: int | np.ndarray, b: int | np.ndarray) -> int | np.ndarray:
    """The product of two bytes, or of arrays of bytes."""
    product = np.where((a == 0) | (b == 0), 0, _POWERS[_LOGS[a] + _LOGS[b]])
    return product.astype(np.uint8) if product.ndim else int(product)


def inverse(a: int) -> int:
    """The byte whose product with a is 1. There is none for 0."""
    if a == 0:
        raise ZeroDivisionError("0 has no inverse")
    return int(_POWERS[255 - _LOGS[a]])
