from collections import Counter


def missing(ordered: list[str], box: list[str]) -> dict[str, int]:
    """How many pieces of each kind were ordered and are not in the box,
    only for kinds of which some are missing."""
    return Counter(ordered) - Counter(box)


def stock(*days: dict[str, int]) -> dict[str, int]:
    """The sum of the changes of each article over all days,
    also where it is 0 or below."""
    total: Counter[str] = Counter()
    for day in days:
        total.update(day)
    return total
