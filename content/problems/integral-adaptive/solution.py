from collections.abc import Callable


def integrate(
    f: Callable[[float], float], a: float, b: float, tolerance: float
) -> float:
    """The area under f between a and b, with more values where they are needed."""

    def refine(a, fa, m, fm, b, fb, whole, tolerance):
        l, r = (a + m) / 2, (m + b) / 2
        fl, fr = f(l), f(r)
        left = (m - a) * (fa + 4 * fl + fm) / 6
        right = (b - m) * (fm + 4 * fr + fb) / 6
        error = (left + right - whole) / 15
        if abs(error) <= tolerance or b - a <= 1e-15 * (abs(a) + abs(b)):
            return left + right + error
        return (refine(a, fa, l, fl, m, fm, left, tolerance / 2)
                + refine(m, fm, r, fr, b, fb, right, tolerance / 2))

    parts, total = 11, 0.0
    fa = f(a)
    for k in range(parts):
        x, y = a + (b - a) * k / parts, a + (b - a) * (k + 1) / parts
        m = (x + y) / 2
        fm, fb = f(m), f(y)
        whole = (y - x) * (fa + 4 * fm + fb) / 6
        total += refine(x, fa, m, fm, y, fb, whole, tolerance / parts)
        fa = fb
    return total
