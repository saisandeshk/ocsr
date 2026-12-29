def times(a: int, b: int, m: int) -> int:
    """The product of the polynomials a and b, reduced modulo m."""
    result, high = 0, 1 << (m.bit_length() - 1)
    while b:
        if b & 1:
            result ^= a
        a <<= 1
        if a & high:
            a ^= m
        b >>= 1
    return result


def _remainder(a: int, f: int) -> int:
    while a.bit_length() >= f.bit_length():
        a ^= f << (a.bit_length() - f.bit_length())
    return a


def factor(m: int) -> int | None:
    """A divisor of m with a degree from 1 to deg m - 1, or None."""
    degree = m.bit_length() - 1
    for f in range(2, 1 << (degree // 2 + 1)):
        if _remainder(m, f) == 0:
            return f
    return None


def reciprocal(a: int, m: int) -> int:
    """The b with times(a, b, m) == 1, for an irreducible m."""
    degree = m.bit_length() - 1
    result, power, exponent = 1, a, 2**degree - 2
    while exponent:
        if exponent & 1:
            result = times(result, power, m)
        power = times(power, power, m)
        exponent >>= 1
    return result
