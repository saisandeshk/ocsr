from collections.abc import Iterable


def scientific_product(factors: Iterable[float]) -> tuple[float, int]:
    """The product as (m, e): it is m * 10**e,
    and the absolute value of m is at least 1 and below 10."""
    m, e = 1.0, 0
    for factor in factors:
        m *= factor
        if m == 0:
            return 0.0, 0
        while abs(m) >= 10:
            m, e = m / 10, e + 1
        while abs(m) < 1:
            m, e = m * 10, e - 1
    return m, e
