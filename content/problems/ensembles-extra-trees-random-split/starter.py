import numpy as np

from _load import load_solution

information_gain = load_solution("decision-trees-information-gain").information_gain


def random_split(
    X: np.ndarray, y: np.ndarray, k: int, rng: np.random.Generator
) -> tuple[int, float, float] | None:
    """The best of k random questions as (feature, threshold, gain), or None.

    X: (N, D). y: (N,), whole numbers.
    """
    ...


def extra_tree(X: np.ndarray, y: np.ndarray, k: int, rng: np.random.Generator) -> dict:
    """A tree of random questions, grown until each leaf is pure
    or cannot be divided."""
    ...


# Ready to use:


def ordinary_tree(X: np.ndarray, y: np.ndarray) -> dict:
    """The tree that tries every threshold, grown until each leaf is pure."""
    return load_solution("decision-trees-best-split-minimal-tree").build_tree(X, y, 100)


def vote(trees: list[dict], X: np.ndarray) -> np.ndarray:
    """What most of the trees say about each row, for the labels 0 and 1."""

    def leaf(node, row):
        while not node["leaf"]:
            node = (
                node["left"]
                if row[node["feature"]] <= node["threshold"]
                else node["right"]
            )
        return node["prediction"]

    return np.array(
        [sum(leaf(tree, row) for tree in trees) > len(trees) / 2 for row in X],
        dtype=int,
    )
