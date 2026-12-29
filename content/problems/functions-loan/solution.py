from fractions import Fraction

Number = int | Fraction
Line = tuple[Number, Number]


def compose(f: Line, g: Line) -> Line:
    """The function "first g, then f". A pair (a, b) stands for x -> a * x + b."""
    (a, b), (c, d) = f, g
    return a * c, a * d + b


def repeat(f: Line, n: int) -> Line:
    """The function f, applied n times."""
    result = (1, 0)
    while n:
        if n % 2:
            result = compose(result, f)
        f = compose(f, f)
        n //= 2
    return result


def payment(debt: Number, rate: Number, months: int) -> Number:
    """What to pay each month so that the debt is 0 in the end."""
    a, b = repeat((1 + rate, -1), months)
    return Fraction(a * debt) / -b
