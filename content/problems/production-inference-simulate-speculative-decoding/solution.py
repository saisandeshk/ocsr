import numpy as np

Tree = list[tuple[int, str]]


def visible(tree: Tree) -> np.ndarray:
    """Which nodes each node may see: its ancestors and itself.

    Booleans, (K, K). A node: (parent or -1, token).
    """
    mask = np.eye(len(tree), dtype=bool)
    for i, (parent, _) in enumerate(tree):
        if parent >= 0:
            mask[i] |= mask[parent]
    return mask


def accept(tree: Tree, first: str, after: list[str]) -> list[str]:
    """The tokens that are added to the text: along the branch that the large model
    agrees with, and one of its own.

    first: its token after the text. after[i]: its token after node i.
    """
    child = {node: i for i, node in enumerate(tree)}
    written, at = [first], -1
    while (at, written[-1]) in child:
        at = child[at, written[-1]]
        written.append(after[at])
    return written
