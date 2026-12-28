import numpy as np


def variance(targets: np.ndarray) -> float:
    """The mean squared distance from the mean. targets: (N,), N may be 0."""
    ...


def variance_reduction(
    parent_targets: np.ndarray, left_targets: np.ndarray, right_targets: np.ndarray
) -> float:
    """How much the variance falls when the group is divided into these two."""
    ...


def find_best_regression_split(
    input: np.ndarray, targets: np.ndarray
) -> tuple[int, float, float] | None:
    """The question "feature <= threshold" that reduces the variance most,
    as (feature, threshold, reduction), or None.

    input: (N, D). targets: (N,).
    """
    ...


def build_regression_tree(
    input: np.ndarray, targets: np.ndarray, max_depth: int
) -> dict:
    """{"leaf": True, "prediction": mean} or {"leaf": False, "feature", "threshold",
    "left", "right"}."""
    ...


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
