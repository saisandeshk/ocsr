import numpy as np

from _load import load_solution

information_gain = load_solution("decision-trees-information-gain").information_gain


def random_split(
    X: np.ndarray, y: np.ndarray, k: int, rng: np.random.Generator
) -> tuple[int, float, float] | None:
    """The best of k random questions as (feature, threshold, gain), or None.

    X: (N, D). y: (N,), whole numbers.
    """
    best = None
    for feature in rng.choice(X.shape[1], size=k, replace=False):
        column = X[:, feature]
        low, high = column.min(), column.max()
        if low == high:
            continue
        threshold = rng.uniform(low, high)
        if threshold >= high:  # by rounding, if the two are neighbors among the floats
            threshold = low
        left = column <= threshold
        gain = information_gain(y, y[left], y[~left])
        if best is None or gain > best[2]:
            best = (int(feature), float(threshold), float(gain))
    return best


def extra_tree(X: np.ndarray, y: np.ndarray, k: int, rng: np.random.Generator) -> dict:
    """A tree of random questions, grown until each leaf is pure
    or cannot be divided."""
    split = random_split(X, y, k, rng) if (y != y[0]).any() else None
    if split is None:
        values, counts = np.unique(y, return_counts=True)
        return {"leaf": True, "prediction": int(values[counts.argmax()])}
    feature, threshold, _ = split
    left = X[:, feature] <= threshold
    return {
        "leaf": False,
        "feature": feature,
        "threshold": threshold,
        "left": extra_tree(X[left], y[left], k, rng),
        "right": extra_tree(X[~left], y[~left], k, rng),
    }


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
