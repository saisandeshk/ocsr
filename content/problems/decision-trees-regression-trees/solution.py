import numpy as np


def variance(targets: np.ndarray) -> float:
    """The mean squared distance from the mean. targets: (N,), N may be 0."""
    return float(np.var(targets)) if len(targets) else 0.0


def variance_reduction(
    parent_targets: np.ndarray, left_targets: np.ndarray, right_targets: np.ndarray
) -> float:
    """How much the variance falls when the group is divided into these two."""
    share = len(left_targets) / len(parent_targets)
    return (
        variance(parent_targets)
        - share * variance(left_targets)
        - (1 - share) * variance(right_targets)
    )


def find_best_regression_split(
    input: np.ndarray, targets: np.ndarray
) -> tuple[int, float, float] | None:
    """The question "feature <= threshold" that reduces the variance most,
    as (feature, threshold, reduction), or None.

    input: (N, D). targets: (N,).
    """
    best, most = None, 0.0
    for feature in range(input.shape[1]):
        column = input[:, feature]
        values = np.unique(column)
        for threshold in (values[:-1] + values[1:]) / 2:
            left = column <= threshold
            reduction = variance_reduction(targets, targets[left], targets[~left])
            if reduction > most + 1e-12:
                best, most = (feature, float(threshold), reduction), reduction
    return best


def build_regression_tree(
    input: np.ndarray, targets: np.ndarray, max_depth: int
) -> dict:
    """{"leaf": True, "prediction": mean} or {"leaf": False, "feature", "threshold",
    "left", "right"}."""
    split = find_best_regression_split(input, targets) if max_depth > 0 else None
    if split is None:
        return {"leaf": True, "prediction": float(targets.mean())}
    feature, threshold, _ = split
    left = input[:, feature] <= threshold
    return {
        "leaf": False,
        "feature": feature,
        "threshold": threshold,
        "left": build_regression_tree(input[left], targets[left], max_depth - 1),
        "right": build_regression_tree(input[~left], targets[~left], max_depth - 1),
    }


def predict_regression_tree(tree: dict, input: np.ndarray) -> np.ndarray:
    """The prediction (N,) for each row of input, (N, D). This one is ready."""

    def leaf(row):
        node = tree
        while not node["leaf"]:
            node = (
                node["left"]
                if row[node["feature"]] <= node["threshold"]
                else node["right"]
            )
        return node["prediction"]

    return np.array([leaf(row) for row in input], dtype=float)
