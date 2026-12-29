from fractions import Fraction


def between(n: int) -> tuple[Fraction, Fraction]:
    """Two fractions with e between them: the sum up to 1/n!, and a bound above it."""
    top, bottom = 1, 1
    for k in range(1, n + 1):
        top, bottom = top * k + 1, bottom * k
    return Fraction(top, bottom), Fraction(top * n + 1, bottom * n)


def digits(n: int) -> str:
    """e with n digits after the point, cut off."""
    top, bottom, k = 1, 1, 0
    while True:
        k += 1
        top, bottom = top * k + 1, bottom * k
        if bottom > 10**n:
            low = 10**n * top // bottom
            if low == 10**n * (top * k + 1) // (bottom * k):
                return f"2.{low - 2 * 10**n:0{n}}"
