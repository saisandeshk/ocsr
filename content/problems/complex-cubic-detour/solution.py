import cmath


def roots(p: float, q: float) -> list[complex]:
    """All three solutions of x**3 == p * x + q."""
    root = cmath.sqrt(q * q / 4 - p**3 / 27)
    cube = max(q / 2 + root, q / 2 - root, key=abs)
    if cube == 0:
        return [0j, 0j, 0j]
    third = cmath.exp(2j * cmath.pi / 3)
    us = [cube ** (1 / 3) * third**k for k in range(3)]
    return [u + p / (3 * u) for u in us]


def real_roots(p: float, q: float) -> list[float]:
    """The real solutions of x**3 == p * x + q, sorted."""
    found = roots(p, q)
    if q * q / 4 - p**3 / 27 < 0:
        return sorted(x.real for x in found)
    return [min(found, key=lambda x: abs(x.imag)).real]
