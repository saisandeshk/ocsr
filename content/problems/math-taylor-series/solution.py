def sine(x: float, tolerance: float) -> tuple[float, int]:
    """The sine of x from its series, and the number of terms that were added.

    The first term that is smaller than the tolerance is left out,
    and everything after it.
    """
    value, terms, term = 0.0, 0, x
    while abs(term) >= tolerance:
        value += term
        terms += 1
        term *= -x * x / ((2 * terms) * (2 * terms + 1))
    return value, terms
