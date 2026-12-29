import numpy as np

PRIMES = [998_244_353, 167_772_161, 469_762_049]


def powers(w: int, count: int, p: int) -> np.ndarray:
    """returns: shape (count,), the powers w^0, w^1, ... modulo p"""
    found = np.ones(1, dtype=np.int64)
    while len(found) < count:
        found = np.concatenate([found, found * pow(w, len(found), p) % p])
    return found[:count]


def transform(a: np.ndarray, w: int, p: int) -> np.ndarray:
    n = len(a)
    all_powers = powers(w, max(n // 2, 1), p)
    X = np.asarray(a, dtype=np.int64).reshape(1, n)
    while len(X) < n:
        size, half = len(X), X.shape[1] // 2
        even, odd = X[:, :half], X[:, half:]
        odd = odd * all_powers[:: n // (2 * size), None] % p
        X = np.concatenate([(even + odd) % p, (even - odd) % p])
    return X.ravel()


def convolve_mod(a: np.ndarray, b: np.ndarray, p: int) -> np.ndarray:
    length = len(a) + len(b) - 1
    n = 1
    while n < length:
        n *= 2
    w = pow(3, (p - 1) // n, p)
    A, B = (transform(np.pad(x, (0, n - len(x))), w, p) for x in (a, b))
    c = transform(A * B % p, pow(w, -1, p), p)
    return c[:length] * pow(n, -1, p) % p


def convolve(a: list[int], b: list[int]) -> list[int]:
    M = PRIMES[0] * PRIMES[1] * PRIMES[2]
    total = 0
    for p in PRIMES:
        c = convolve_mod(*(np.array([v % p for v in x]) for x in (a, b)), p)
        rest = M // p
        total = total + c.astype(object) * (rest * pow(rest, -1, p))
    return [v - M if v > M // 2 else v for v in (int(v) % M for v in total)]


def multiply(x: str, y: str) -> str:
    def groups(text: str) -> list[int]:
        """returns: the number in groups of four digits, the lowest first"""
        return [int(text[max(i - 4, 0) : i]) for i in range(len(text), 0, -4)]

    digits, carry = [], 0
    for value in convolve(groups(x), groups(y)):
        carry, rest = divmod(value + carry, 10_000)
        digits.append(f"{rest:04}")
    return (str(carry) + "".join(reversed(digits))).lstrip("0") or "0"
