import math


def cost_per_success(costs: list[float], successes: list[bool]) -> float:
    """What one success has cost, with the failed runs paid for as well."""
    ...


def pareto_front(points: list[tuple[float, float]]) -> list[int]:
    """The indices of the points (cost, rate) that no other point beats,
    in rising order."""
    ...
