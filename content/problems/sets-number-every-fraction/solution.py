from fractions import Fraction


def fraction(n: int) -> Fraction:
    """The fraction with the number n, counted row by row through the tree."""
    a, b = 1, 1
    for step in bin(n)[3:]:  # behind "0b1"
        if step == "0":
            b += a
        else:
            a += b
    return Fraction(a, b)


def number(q: Fraction | int) -> int:
    """The number of a positive fraction."""
    a, b = Fraction(q).as_integer_ratio()
    steps = []
    while a != b:
        if a < b:
            steps.append("0")
            b -= a
        else:
            steps.append("1")
            a -= b
    return int("1" + "".join(reversed(steps)), 2)
