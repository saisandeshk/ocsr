import numpy as np

from _load import load_solution

gini_impurity = load_solution("decision-trees-gini-impurity").gini_impurity


def information_gain(
    parent_labels: np.ndarray, left_labels: np.ndarray, right_labels: np.ndarray
) -> float:
    """How much the impurity falls when the group is divided into these two."""
    share = len(left_labels) / len(parent_labels)
    after = share * gini_impurity(left_labels) + (1 - share) * gini_impurity(
        right_labels
    )
    return gini_impurity(parent_labels) - after
