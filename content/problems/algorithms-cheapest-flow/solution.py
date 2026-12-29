from math import inf

Edge = tuple[int, int, int, int]
Arc = tuple[int, int, int, int, int]


def residual(edges: list[Edge], flow: list[int]) -> list[Arc]:
    """returns: (u, v, cost, room, sign and number of the edge) of what can change"""
    found = []
    for i, ((u, v, capacity, cost), units) in enumerate(zip(edges, flow)):
        if not 0 <= units <= capacity:
            raise ValueError(f"{units} units on edge {i} with room for {capacity}")
        if units < capacity:
            found.append((u, v, cost, capacity - units, i))
        if units > 0:
            found.append((v, u, -cost, units, ~i))
    return found


def distances(n: int, arcs: list[Arc], start: list) -> tuple[list, list] | None:
    """returns: the cheapest costs and the last arc of each way, or None"""
    cost_to, arrived = list(start), [None] * n
    for _ in range(n + 1):
        changed = False
        for arc in arcs:
            u, v, cost, *_ = arc
            if cost_to[u] + cost < cost_to[v]:
                cost_to[v], arrived[v], changed = cost_to[u] + cost, arc, True
        if not changed:
            return cost_to, arrived
    return None


def prices(n: int, edges: list[Edge], flow: list[int]) -> list[int] | None:
    found = distances(n, residual(edges, flow), [0] * n)
    return found and found[0]


def cheapest(
    n: int, edges: list[Edge], source: int, sink: int, amount: int
) -> list[int] | None:
    flow = [0] * len(edges)
    start = [0 if node == source else inf for node in range(n)]
    while amount:
        _, arrived = distances(n, residual(edges, flow), start)
        if arrived[sink] is None:
            return None
        path, node = [], sink
        while node != source:
            path.append(arrived[node])
            node = arrived[node][0]
        units = min(amount, *(room for _, _, _, room, _ in path))
        for *_, i in path:
            if i >= 0:
                flow[i] += units
            else:
                flow[~i] -= units
        amount -= units
    return flow


def assign(costs: list[list[int]]) -> list[int]:
    n = len(costs)
    least = min((cost for row in costs for cost in row), default=0)
    source, sink = 2 * n, 2 * n + 1
    edges = [(i, n + j, 1, costs[i][j] - least) for i in range(n) for j in range(n)]
    edges += [(source, i, 1, 0) for i in range(n)]
    edges += [(n + j, sink, 1, 0) for j in range(n)]
    flow = cheapest(2 * n + 2, edges, source, sink, n)
    return [flow[i * n : (i + 1) * n].index(1) for i in range(n)]
