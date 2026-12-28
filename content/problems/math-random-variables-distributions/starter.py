from collections.abc import Callable, Hashable
from fractions import Fraction

Distribution = dict[Hashable, Fraction | float]


def combine(X: Distribution, Y: Distribution, f: Callable) -> Distribution:
    """The distribution of f(x, y), if x is drawn from X and,
    independently of it, y from Y."""
    ...


def chance(X: Distribution, event: Callable[[Hashable], bool]) -> Fraction | float:
    """The probability that event(x) is true, if x is drawn from X."""
    ...
