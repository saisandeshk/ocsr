from collections.abc import Set
from math import prod

Tables = dict[str, float]
Joins = dict[tuple[str, str], float]
Plan = str | tuple["Plan", "Plan"]


def rows(tables: Tables, joins: Joins, group: Set[str]) -> float:
    inside = (s for (a, b), s in joins.items() if a in group and b in group)
    return float(prod(tables[t] for t in group) * prod(inside))


def names(plan: Plan) -> set[str]:
    return {plan} if isinstance(plan, str) else names(plan[0]) | names(plan[1])


def price(tables: Tables, joins: Joins, plan: Plan) -> float:
    if isinstance(plan, str):
        return 0.0
    here = rows(tables, joins, names(plan))
    return here + sum(price(tables, joins, side) for side in plan)


def best_plan(
    tables: Tables, joins: Joins, left_deep: bool = False
) -> tuple[float, Plan]:
    order = list(tables)
    bit = {t: 1 << i for i, t in enumerate(order)}
    near = [0] * (1 << len(order))
    for a, b in joins:
        near[bit[a]] |= bit[b]
        near[bit[b]] |= bit[a]
    best: dict[int, tuple[float, Plan]] = {bit[t]: (0.0, t) for t in order}
    for group in range(1, 1 << len(order)):
        lowest = group & -group
        near[group] = near[lowest] | near[group ^ lowest]
        cheapest = None
        for right in parts(group, left_deep):
            left = group ^ right
            if left in best and right in best and near[left] & right:
                cost = best[left][0] + best[right][0]
                if cheapest is None or cost < cheapest[0]:
                    cheapest = cost, left, right
        if cheapest:
            cost, left, right = cheapest
            here = rows(tables, joins, {t for t in order if bit[t] & group})
            best[group] = cost + here, (best[left][1], best[right][1])
    return best[(1 << len(order)) - 1]


def parts(group: int, single: bool):
    """yields: the parts that can be the right side, only single tables if asked"""
    part = group
    if single:
        while part:
            yield part & -part
            part &= part - 1
    else:
        while part := (part - 1) & group:
            if part > group ^ part:
                yield part
