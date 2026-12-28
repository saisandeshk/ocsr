from graphlib import TopologicalSorter

Plan = dict[str, tuple[float, list[str]]]


def schedule(plan: Plan) -> tuple[dict[str, tuple[float, float]], float]:
    """When each step begins and how much later it could,
    and how long the whole takes."""
    ...
