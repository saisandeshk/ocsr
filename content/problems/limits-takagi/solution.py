from fractions import Fraction

Number = int | Fraction


def takagi(x: Number) -> Number:
    """The sum of s(2**k * x) / 2**k over all k, where s is the distance from the
    nearest whole number."""
    x = Fraction(x) % 1
    seen, sums, total, weight = {}, [], Fraction(0), Fraction(1)
    while x not in seen:
        seen[x] = len(sums)
        sums.append(total)
        total += weight * min(x, 1 - x)
        weight /= 2
        x = 2 * x % 1
    before, length = sums[seen[x]], len(sums) - seen[x]
    return before + (total - before) / (1 - Fraction(1, 2**length))


def slope(x: Number, n: int) -> Number:
    """The slope of the line over the interval of width 1 / 2**n that contains x."""
    j = x * 2**n // 1
    return (takagi(Fraction(j + 1, 2**n)) - takagi(Fraction(j, 2**n))) * 2**n


def tolerance(epsilon: Number) -> Number:
    """How close x and y must be so that takagi(x), takagi(y) differ by <= epsilon."""
    n = 1
    while Fraction(1, 2**n) > Fraction(epsilon) / 2:
        n += 1
    return Fraction(epsilon) / (2 * n)
