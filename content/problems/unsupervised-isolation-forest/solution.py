import math

import numpy as np


def expected_cuts(n: int) -> float:
    """How many random cuts it takes on average to isolate a point among n.

    This one is ready.
    """
    return 2 * (math.log(n - 1) + 0.5772156649) - 2 * (n - 1) / n if n > 1 else 0.0


def build_isolation_tree(
    input: np.ndarray, max_depth: int, rng: np.random.Generator
) -> dict:
    """{"leaf": True, "size"} or {"leaf": False, "feature", "threshold", "left",
    "right"}. input: (N, D)."""
    leaf = {"leaf": True, "size": len(input)}
    if max_depth == 0 or len(input) <= 1:
        return leaf
    feature = int(rng.integers(input.shape[1]))
    column = input[:, feature]
    if column.min() == column.max():
        return leaf
    threshold = rng.uniform(column.min(), column.max())
    left = column < threshold
    return {
        "leaf": False,
        "feature": feature,
        "threshold": threshold,
        "left": build_isolation_tree(input[left], max_depth - 1, rng),
        "right": build_isolation_tree(input[~left], max_depth - 1, rng),
    }


def path_length(tree: dict, x: np.ndarray) -> float:
    """The number of questions until the row x is in its leaf,
    and what is expected for the rows left there."""
    asked = 0
    while not tree["leaf"]:
        tree = tree["left"] if x[tree["feature"]] < tree["threshold"] else tree["right"]
        asked += 1
    return asked + expected_cuts(tree["size"])


def anomaly_scores(
    forest: list[dict], input: np.ndarray, sample_size: int
) -> np.ndarray:
    """A score for each row: 0.5 is average, and near 1 is strange.

    input: (M, D). Returns (M,).
    """
    lengths = np.array([[path_length(tree, x) for tree in forest] for x in input])
    return 2.0 ** (-lengths.mean(axis=1) / expected_cuts(sample_size))
