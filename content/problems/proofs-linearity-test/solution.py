import numpy as np


def table(s: int, n: int) -> np.ndarray:
    """(2**n,): for each x the sum modulo 2 of the bits that s and x have in common."""
    return np.bitwise_count(np.arange(2**n) & s) % 2


def failures(f: np.ndarray, rounds: int, rng: np.random.Generator) -> float:
    """The share of random pairs (x, y) for which f(x) + f(y) is not f(x ^ y).

    f: (2**n,), zeros and ones.
    """
    x, y = rng.integers(len(f), size=(2, rounds))
    return float(np.mean(f[x] ^ f[y] ^ f[x ^ y]))


def read(f: np.ndarray, x: int, rounds: int, rng: np.random.Generator) -> int:
    """What should stand at place x, by a vote of random pairs of other places."""
    r = rng.integers(len(f), size=rounds)
    return int(np.mean(f[x ^ r] ^ f[r]) > 0.5)


# Ready to use:


def distance(f: np.ndarray) -> float:
    """The share of entries in which f differs from the nearest linear table.

    It compares f with all 2**n linear tables, by a fast Walsh-Hadamard transform.
    """
    c = 1.0 - 2.0 * f
    half = len(f) // 2
    while half:
        c = c.reshape(-1, 2, half)
        c = np.stack([c[:, 0] + c[:, 1], c[:, 0] - c[:, 1]], axis=1).ravel()
        half //= 2
    return float((1 - c.max() / len(f)) / 2)
