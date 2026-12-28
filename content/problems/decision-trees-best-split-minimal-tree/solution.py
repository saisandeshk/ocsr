import numpy as np

from _load import load_solution

gini_impurity = load_solution("decision-trees-gini-impurity").gini_impurity
information_gain = load_solution("decision-trees-information-gain").information_gain


def find_best_split(
    input: np.ndarray, labels: np.ndarray
) -> tuple[int, float, float] | None:
    """The question "feature <= threshold" that gains most,
    as (feature, threshold, gain), or None.

    input: (N, D). labels: (N,), whole numbers.
    """
    best, most = None, 0.0
    for feature in range(input.shape[1]):
        column = input[:, feature]
        values = np.unique(column)
        for threshold in (values[:-1] + values[1:]) / 2:
            left = column <= threshold
            gain = information_gain(labels, labels[left], labels[~left])
            if gain > most + 1e-12:
                best, most = (feature, float(threshold), float(gain)), gain
    return best


def build_tree(input: np.ndarray, labels: np.ndarray, max_depth: int) -> dict:
    """{"leaf": True, "prediction": label} or {"leaf": False, "feature", "threshold",
    "left", "right"}."""
    split = (
        find_best_split(input, labels)
        if max_depth > 0 and gini_impurity(labels) > 0
        else None
    )
    if split is None:
        values, counts = np.unique(labels, return_counts=True)
        return {"leaf": True, "prediction": int(values[counts.argmax()])}
    feature, threshold, _ = split
    left = input[:, feature] <= threshold
    return {
        "leaf": False,
        "feature": feature,
        "threshold": threshold,
        "left": build_tree(input[left], labels[left], max_depth - 1),
        "right": build_tree(input[~left], labels[~left], max_depth - 1),
    }


def predict_tree(tree: dict, input: np.ndarray) -> np.ndarray:
    """The prediction (N,) for each row of input, (N, D)."""

    def leaf(row):
        node = tree
        while not node["leaf"]:
            node = (
                node["left"]
                if row[node["feature"]] <= node["threshold"]
                else node["right"]
            )
        return node["prediction"]

    return np.array([leaf(row) for row in input], dtype=int)
