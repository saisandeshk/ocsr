from fractions import Fraction
from math import inf

Number = int | Fraction


def leading(coefficients: list[Number], a: Number) -> tuple[int, Number]:
    """The pair (m, b) for which the polynomial behaves like b * (x - a)**m near a."""
    order = 0
    while True:
        value, quotient = 0, []
        for c in reversed(coefficients):
            value = value * a + c
            quotient.append(value)
        if value != 0:
            return order, value
        coefficients = quotient[-2::-1]
        order += 1


def limit(p: list[Number], q: list[Number], a: Number) -> Number | float | None:
    """The limit of p(x) / q(x) for x -> a: a number, inf, -inf, or None."""
    if not any(p):
        return 0
    (m, b), (n, c) = leading(p, a), leading(q, a)
    if m > n:
        return 0
    if m == n:
        return Fraction(b) / c
    if (n - m) % 2:
        return None
    return inf if b * c > 0 else -inf
