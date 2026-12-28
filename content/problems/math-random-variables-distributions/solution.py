from collections.abc import Callable, Hashable
from fractions import Fraction

Distribution = dict[Hashable, Fraction | float]


def combine(X: Distribution, Y: Distribution, f: Callable) -> Distribution:
    """The distribution of f(x, y), if x is drawn from X and,
    independently of it, y from Y."""
    Z = {}
    for x, p in X.items():
        for y, q in Y.items():
            z = f(x, y)
            Z[z] = Z.get(z, 0) + p * q
    return Z


def chance(X: Distribution, event: Callable[[Hashable], bool]) -> Fraction | float:
    """The probability that event(x) is true, if x is drawn from X."""
    return sum(p for x, p in X.items() if event(x))
