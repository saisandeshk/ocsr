import numpy as np

Tree = list[tuple[int, str]]


def visible(tree: Tree) -> np.ndarray:
    """Which nodes each node may see: its ancestors and itself.

    Booleans, (K, K). A node: (parent or -1, token).
    """
    ...


def accept(tree: Tree, first: str, after: list[str]) -> list[str]:
    """The tokens that are added to the text: along the branch that the large model
    agrees with, and one of its own.

    first: its token after the text. after[i]: its token after node i.
    """
    ...
