from fractions import Fraction


def digits(p: int, q: int, base: int = 10) -> tuple[list[int], list[int]]:
    """The digits of p / q behind the point, for 0 <= p < q: those before the
    repetition and those that repeat."""
    found, seen = [], {}
    while p and p not in seen:
        seen[p] = len(found)
        digit, p = divmod(p * base, q)
        found.append(digit)
    begin = seen[p] if p else len(found)
    return found[:begin], found[begin:]


def fraction(start: list[int], cycle: list[int], base: int = 10) -> Fraction:
    """The number with these digits behind the point, where cycle repeats forever."""

    def whole(ds):
        n = 0
        for d in ds:
            n = n * base + d
        return n

    x = Fraction(whole(start))
    if cycle:
        x += Fraction(whole(cycle), base ** len(cycle) - 1)
    return x / base ** len(start)
