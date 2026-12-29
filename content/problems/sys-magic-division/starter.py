def magic(d: int, limit: int) -> tuple[int, int]:
    """m and the smallest s with x // d == x * m >> s for all x from 0 to the limit."""
    ...


def divide(x: int, m: int, s: int) -> int:
    """The quotient of x, cut off toward zero, for the divisor of this pair."""
    ...


def divisor(m: int, s: int) -> int:
    """The number by which a product with m and a shift by s divide."""
    ...
