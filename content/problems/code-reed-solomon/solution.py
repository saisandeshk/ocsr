from functools import cache

from _load import load_solution


@cache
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


def solve(A: list[list[int]], b: list[int]) -> list[int] | None:
    rows = [[*row, right] for row, right in zip(A, b)]
    leads: list[int] = []
    for column in range(len(A[0])):
        top = len(leads)
        at = next((i for i in range(top, len(rows)) if rows[i][column]), None)
        if at is None:
            continue
        inverse = next(v for v in range(256) if multiply(v, rows[at][column]) == 1)
        lead = [multiply(inverse, v) for v in rows[at]]
        rows[at], rows[top] = rows[top], lead
        for i, row in enumerate(rows):
            if i != top and row[column]:
                rows[i] = [v ^ multiply(row[column], w) for v, w in zip(row, lead)]
        leads.append(column)
    if any(row[-1] for row in rows[len(leads) :]):
        return None
    x = [0] * len(A[0])
    for column, row in zip(leads, rows):
        x[column] = row[-1]
    return x


def correct(word: bytes, k: int) -> bytes:
    n = len(word)
    t = (n - k) // 2
    A, b = [], []
    for x, w in enumerate(word):
        powers = [1]
        while len(powers) < k + t:
            powers.append(multiply(powers[-1], x))
        A.append(powers + [multiply(w, power) for power in powers[:t]])
        b.append(multiply(w, powers[t]))
    found = solve(A, b)
    if found is None:
        raise ValueError("too many mistakes")

    def locator(x: int) -> int:
        value = 1
        for coefficient in reversed(found[k + t :]):
            value = multiply(value, x) ^ coefficient
        return value

    text = rebuild({x: w for x, w in enumerate(word) if locator(x)}, k)
    if sum(a != c for a, c in zip(encode(text, n - k), word)) > t:
        raise ValueError("too many mistakes")
    return text


def encode(text: bytes, extra: int) -> bytes:
    n = len(text) + extra
    return b"".join(load_solution("case-erasure").encode(text, len(text), n))


def rebuild(known: dict[int, int], k: int) -> bytes:
    pieces = {place: bytes([value]) for place, value in known.items()}
    return load_solution("case-erasure").decode(pieces, k, k)
