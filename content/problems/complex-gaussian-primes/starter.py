Gaussian = tuple[int, int]


def divide(z: Gaussian, w: Gaussian) -> tuple[Gaussian, Gaussian]:
    """Quotient q and remainder r with z == q * w + r, the norm of r at most half
    of that of w. A pair (a, b) stands for a + bi."""
    ...


def gcd(z: Gaussian, w: Gaussian) -> Gaussian:
    """The greatest common divisor a + bi with a > 0 and b >= 0."""
    ...


def two_squares(p: int) -> tuple[int, int] | None:
    """Numbers 0 < a <= b with a * a + b * b == p for a prime p, or None."""
    ...
