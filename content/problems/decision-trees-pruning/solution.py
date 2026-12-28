import numpy as np

from _load import load_solution

gini_impurity = load_solution("decision-trees-gini-impurity").gini_impurity
find_best_split = load_solution(
    "decision-trees-best-split-minimal-tree"
).find_best_split
predict_tree = load_solution("decision-trees-best-split-minimal-tree").predict_tree


def _leaf(label: int) -> dict:
    return {"leaf": True, "prediction": label, "default": label}


def build_tree_pre_pruned(
    input: np.ndarray, labels: np.ndarray, max_depth: int, min_samples_leaf: int = 1
) -> dict:
    """A tree in which no leaf has fewer than min_samples_leaf rows,
    with the most frequent label as "default" in each node.

    input: (N, D). labels: (N,).
    """
    values, counts = np.unique(labels, return_counts=True)
    default = int(values[counts.argmax()])
    split = (
        find_best_split(input, labels)
        if max_depth > 0 and gini_impurity(labels) > 0
        else None
    )
    if split is None:
        return _leaf(default)
    feature, threshold, _ = split
    left = input[:, feature] <= threshold
    if min(left.sum(), (~left).sum()) < min_samples_leaf:
        return _leaf(default)
    return {
        "leaf": False,
        "feature": feature,
        "threshold": threshold,
        "default": default,
        "left": build_tree_pre_pruned(
            input[left], labels[left], max_depth - 1, min_samples_leaf
        ),
        "right": build_tree_pre_pruned(
            input[~left], labels[~left], max_depth - 1, min_samples_leaf
        ),
    }


def prune_tree(tree: dict, input_val: np.ndarray, labels_val: np.ndarray) -> dict:
    """The tree without the branches that do no better than a leaf on rows that it has
    not seen, (M, D) and (M,)."""
    if tree["leaf"]:
        return tree
    left = input_val[:, tree["feature"]] <= tree["threshold"]
    branch = {
        **tree,
        "left": prune_tree(tree["left"], input_val[left], labels_val[left]),
        "right": prune_tree(tree["right"], input_val[~left], labels_val[~left]),
    }
    mistakes = np.sum(predict_tree(branch, input_val) != labels_val)
    return (
        _leaf(tree["default"])
        if np.sum(labels_val != tree["default"]) <= mistakes
        else branch
    )
