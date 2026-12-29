Gaussian = tuple[int, int]


def divide(z: Gaussian, w: Gaussian) -> tuple[Gaussian, Gaussian]:
    """Quotient q and remainder r with z == q * w + r, the norm of r at most half
    of that of w. A pair (a, b) stands for a + bi."""
    (a, b), (c, d) = z, w
    n = c * c + d * d
    x = (2 * (a * c + b * d) + n) // (2 * n)
    y = (2 * (b * c - a * d) + n) // (2 * n)
    return (x, y), (a - (x * c - y * d), b - (x * d + y * c))


def gcd(z: Gaussian, w: Gaussian) -> Gaussian:
    """The greatest common divisor a + bi with a > 0 and b >= 0."""
    while w != (0, 0):
        z, w = w, divide(z, w)[1]
    a, b = z
    while not (a > 0 and b >= 0):
        a, b = -b, a
    return a, b


def two_squares(p: int) -> tuple[int, int] | None:
    """Numbers 0 < a <= b with a * a + b * b == p for a prime p, or None."""
    if p == 2:
        return 1, 1
    if p % 4 == 3:
        return None
    g = 2
    while pow(g, (p - 1) // 2, p) != p - 1:
        g += 1
    a, b = gcd((p, 0), (pow(g, (p - 1) // 4, p), 1))
    return min(a, b), max(a, b)
