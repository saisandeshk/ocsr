from graphlib import TopologicalSorter

Plan = dict[str, tuple[float, list[str]]]


def schedule(plan: Plan) -> tuple[dict[str, tuple[float, float]], float]:
    """When each step begins and how much later it could,
    and how long the whole takes."""
    if unknown := {x for _, needs in plan.values() for x in needs} - set(plan):
        raise ValueError(f"not in the plan: {sorted(unknown)}")
    order = list(
        TopologicalSorter(
            {step: needs for step, (_, needs) in plan.items()}
        ).static_order()
    )
    begin: dict[str, float] = {}
    for step in order:
        begin[step] = max((begin[x] + plan[x][0] for x in plan[step][1]), default=0)
    total = max((begin[x] + plan[x][0] for x in plan), default=0)
    latest_end = dict.fromkeys(plan, total)
    for step in reversed(order):
        seconds, needs = plan[step]
        for x in needs:
            latest_end[x] = min(latest_end[x], latest_end[step] - seconds)
    return {x: (begin[x], latest_end[x] - plan[x][0] - begin[x]) for x in plan}, total
