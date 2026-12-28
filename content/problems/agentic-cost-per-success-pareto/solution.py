import math


def cost_per_success(costs: list[float], successes: list[bool]) -> float:
    """What one success has cost, with the failed runs paid for as well."""
    wins = sum(successes)
    return sum(costs) / wins if wins else math.inf


def pareto_front(points: list[tuple[float, float]]) -> list[int]:
    """The indices of the points (cost, rate) that no other point beats,
    in rising order."""
    front = []
    for i in sorted(range(len(points)), key=lambda i: (points[i][0], -points[i][1])):
        if (
            not front
            or points[i][1] > points[front[-1]][1]
            or points[i] == points[front[-1]]
        ):
            front.append(i)
    return sorted(front)
