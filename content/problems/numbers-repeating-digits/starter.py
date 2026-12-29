from fractions import Fraction


def digits(p: int, q: int, base: int = 10) -> tuple[list[int], list[int]]:
    """The digits of p / q behind the point, for 0 <= p < q: those before the
    repetition and those that repeat."""
    ...


def fraction(start: list[int], cycle: list[int], base: int = 10) -> Fraction:
    """The number with these digits behind the point, where cycle repeats forever."""
    ...
