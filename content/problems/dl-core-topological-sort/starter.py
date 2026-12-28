from _load import load_solution

Value = load_solution("dl-core-graph-node").Value


def build_topo_order(root: Value) -> list[Value]:
    """root and all that it was made from, each once and behind everything in its _prev.

    root is the last.
    """
    ...
