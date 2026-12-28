import math

Option = tuple[str, float, float]


def expected_cost(order: list[Option]) -> float:
    """The mean cost of trying these one after the other until one works."""
    total, reached = 0.0, 1.0
    for _, cost, chance in order:
        total += reached * cost
        reached *= 1 - chance
    return total


def best_order(options: list[Option]) -> list[Option]:
    """The options in the order that costs the least on average."""
    return sorted(options, key=lambda o: o[1] / o[2] if o[2] else math.inf)


def chance_of_success(options: list[Option]) -> float:
    """How likely it is that at least one of them works."""
    return 1 - math.prod(1 - chance for _, _, chance in options)
