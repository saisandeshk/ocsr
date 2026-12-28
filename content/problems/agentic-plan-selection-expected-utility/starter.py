import math

Option = tuple[str, float, float]


def expected_cost(order: list[Option]) -> float:
    """The mean cost of trying these one after the other until one works."""
    ...


def best_order(options: list[Option]) -> list[Option]:
    """The options in the order that costs the least on average."""
    ...


def chance_of_success(options: list[Option]) -> float:
    """How likely it is that at least one of them works."""
    ...
