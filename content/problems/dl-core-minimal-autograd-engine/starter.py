from _load import load_solution

Value = load_solution("dl-core-graph-node").Value
build_topo_order = load_solution("dl-core-topological-sort").build_topo_order


def backward(root: Value) -> None:
    """Computes the gradient of root for everything it was made from.

    Leaves add it to what they have.
    """
    ...
