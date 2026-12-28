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
    ...


def build_tree(input: np.ndarray, labels: np.ndarray, max_depth: int) -> dict:
    """{"leaf": True, "prediction": label} or {"leaf": False, "feature", "threshold",
    "left", "right"}."""
    ...


def predict_tree(tree: dict, input: np.ndarray) -> np.ndarray:
    """The prediction (N,) for each row of input, (N, D)."""
    ...
