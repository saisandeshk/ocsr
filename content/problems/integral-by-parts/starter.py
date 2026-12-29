from fractions import Fraction

Number = int | Fraction
Polynomial = list[Number]


def times_exp(p: Polynomial, a: Number) -> Polynomial:
    """The polynomial q for which q(x) * exp(a * x) has the derivative
    p(x) * exp(a * x)."""
    ...


def times_sine(p: Polynomial, w: Number) -> tuple[Polynomial, Polynomial]:
    """The polynomials u and v for which u(x) * cos(w * x) + v(x) * sin(w * x) has the
    derivative p(x) * sin(w * x)."""
    ...


def area_to_infinity(p: Polynomial) -> Number:
    """The area under p(x) * exp(-x) for x from 0 to infinity."""
    ...
