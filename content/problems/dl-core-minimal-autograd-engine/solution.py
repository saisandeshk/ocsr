from _load import load_solution

Value = load_solution("dl-core-graph-node").Value
build_topo_order = load_solution("dl-core-topological-sort").build_topo_order


def backward(root: Value) -> None:
    """Computes the gradient of root for everything it was made from.

    Leaves add it to what they have.
    """
    order = build_topo_order(root)
    for value in order:
        if (
            value._prev
        ):  # made from others: what an earlier call has left here must not flow again
            value.grad = 0.0
    root.grad = 1.0
    for value in reversed(order):
        value._backward()
