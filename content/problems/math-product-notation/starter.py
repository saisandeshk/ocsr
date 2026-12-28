from collections.abc import Iterable


def scientific_product(factors: Iterable[float]) -> tuple[float, int]:
    """The product as (m, e): it is m * 10**e,
    and the absolute value of m is at least 1 and below 10."""
    ...
