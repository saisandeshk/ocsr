import math
from statistics import NormalDist

NORMAL = NormalDist()


def two_proportion_test(
    sold_a: int, seen_a: int, sold_b: int, seen_b: int
) -> tuple[float, float, tuple[float, float]]:
    """The difference of the rates (b minus a), the two-sided p-value,
    and the 95 % interval of the difference."""
    ...
