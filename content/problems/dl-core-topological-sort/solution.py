from _load import load_solution

Value = load_solution("dl-core-graph-node").Value


def build_topo_order(root: Value) -> list[Value]:
    """root and all that it was made from, each once and behind everything in its _prev.

    root is the last.
    """
    order, seen = [], {root}
    path = [
        (root, iter(root._prev))
    ]  # the way from root to here, and what is still to be visited at each step
    while path:
        value, parents = path[-1]
        new = next((p for p in parents if p not in seen), None)
        if new is None:
            order.append(value)
            path.pop()
        else:
            seen.add(new)
            path.append((new, iter(new._prev)))
    return order
