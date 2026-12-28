from collections.abc import Iterable


def is_used_up_by_a_loop(items: Iterable) -> bool:
    """Whether one can walk through these items only once. Takes nothing out of them."""
    return iter(items) is items


def shares(numbers: Iterable[float]) -> list[float]:
    """The share of each number in the sum of all,
    for anything that one can walk through."""
    kept = list(numbers)
    total = sum(kept)
    return [n / total for n in kept]
