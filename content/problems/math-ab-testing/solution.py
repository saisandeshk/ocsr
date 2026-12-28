import math
from statistics import NormalDist

NORMAL = NormalDist()


def two_proportion_test(
    sold_a: int, seen_a: int, sold_b: int, seen_b: int
) -> tuple[float, float, tuple[float, float]]:
    """The difference of the rates (b minus a), the two-sided p-value,
    and the 95 % interval of the difference."""
    p_a, p_b = sold_a / seen_a, sold_b / seen_b
    difference = p_b - p_a
    together = (sold_a + sold_b) / (seen_a + seen_b)
    se_0 = math.sqrt(together * (1 - together) * (1 / seen_a + 1 / seen_b))
    p_value = 2 * NORMAL.cdf(-abs(difference) / se_0) if se_0 else 1.0
    se = math.sqrt(p_a * (1 - p_a) / seen_a + p_b * (1 - p_b) / seen_b)
    reach = NORMAL.inv_cdf(0.975) * se
    return difference, p_value, (difference - reach, difference + reach)
