from math import isqrt


def pi_between(doublings: int, digits: int) -> tuple[int, int]:
    """Whole numbers low and high with low <= pi * 10**digits <= high, from polygons
    with 6 * 2**doublings sides inside and around a circle."""
    one = 10**digits
    square = one * one
    c_low = isqrt(3 * square)  # never too large
    c_high = c_low + 1  # never too small
    for _ in range(doublings):
        c_low += isqrt(square + c_low**2)
        c_high += isqrt(square + c_high**2) + 1
    sides = 6 * 2**doublings
    h_high = isqrt(square + c_high**2) + 1
    return sides * square // h_high, -(-sides * square // c_low)
