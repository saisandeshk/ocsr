def times(a: int, b: int, m: int) -> int:
    """The product of the polynomials a and b, reduced modulo m."""
    ...


def factor(m: int) -> int | None:
    """A divisor of m with a degree from 1 to deg m - 1, or None."""
    ...


def reciprocal(a: int, m: int) -> int:
    """The b with times(a, b, m) == 1, for an irreducible m."""
    ...
