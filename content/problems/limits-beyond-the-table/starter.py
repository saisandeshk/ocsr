from fractions import Fraction
from math import inf

Number = int | Fraction


def leading(coefficients: list[Number], a: Number) -> tuple[int, Number]:
    """The pair (m, b) for which the polynomial behaves like b * (x - a)**m near a."""
    ...


def limit(p: list[Number], q: list[Number], a: Number) -> Number | float | None:
    """The limit of p(x) / q(x) for x -> a: a number, inf, -inf, or None."""
    ...
