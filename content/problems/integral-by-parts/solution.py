from fractions import Fraction

Number = int | Fraction
Polynomial = list[Number]


def _derivative(p: Polynomial) -> Polynomial:
    return [k * c for k, c in enumerate(p)][1:]


def times_exp(p: Polynomial, a: Number) -> Polynomial:
    """The polynomial q for which q(x) * exp(a * x) has the derivative
    p(x) * exp(a * x)."""
    if not p:
        return []
    rest = times_exp(_derivative(p), a)
    return [(c - r) / Fraction(a) for c, r in zip(p, [*rest, 0])]


def times_sine(p: Polynomial, w: Number) -> tuple[Polynomial, Polynomial]:
    """The polynomials u and v for which u(x) * cos(w * x) + v(x) * sin(w * x) has the
    derivative p(x) * sin(w * x)."""
    if not p:
        return [], []
    first = _derivative(p)
    u, v = times_sine(_derivative(first), w)
    zeros, w = [0] * (len(p) - len(u)), Fraction(w)
    return ([-c / w - r / w**2 for c, r in zip(p, u + zeros)],
            [(c - r) / w**2 for c, r in zip([*first, 0], v + zeros)])


def area_to_infinity(p: Polynomial) -> Number:
    """The area under p(x) * exp(-x) for x from 0 to infinity."""
    return -times_exp(p, -1)[0]
