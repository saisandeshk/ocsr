from itertools import count


def magic(d: int, limit: int) -> tuple[int, int]:
    """m and the smallest s with x // d == x * m >> s for all x from 0 to the limit."""
    worst = (limit + 1) // d * d - 1  # the largest x directly below a multiple of d
    for s in count():
        m = -(-(1 << s) // d)
        if worst * (m * d - (1 << s)) < 1 << s:
            return m, s


def divide(x: int, m: int, s: int) -> int:
    """The quotient of x, cut off toward zero, for the divisor of this pair."""
    return -(-x * m >> s) if x < 0 else x * m >> s


def divisor(m: int, s: int) -> int:
    """The number by which a product with m and a shift by s divide."""
    return -(-(1 << s) // m)
