import numpy as np

from _load import load_solution

information_gain = load_solution("decision-trees-information-gain").information_gain
build_tree = load_solution("decision-trees-best-split-minimal-tree").build_tree


def feature_importances(
    tree: dict, input: np.ndarray, labels: np.ndarray, n_features: int
) -> np.ndarray:
    """The share of each column, (D,), in everything that the questions of the tree have
    gained. input: (N, D)."""
    total = np.zeros(n_features)

    def walk(node: dict, X: np.ndarray, y: np.ndarray) -> None:
        if node["leaf"]:
            return
        left = X[:, node["feature"]] <= node["threshold"]
        total[node["feature"]] += (
            len(y) / len(labels) * information_gain(y, y[left], y[~left])
        )
        walk(node["left"], X[left], y[left])
        walk(node["right"], X[~left], y[~left])

    walk(tree, input, labels)
    return total / total.sum() if total.any() else total
