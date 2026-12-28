import numpy as np

from _load import load_solution

gini_impurity = load_solution("decision-trees-gini-impurity").gini_impurity
find_best_split = load_solution(
    "decision-trees-best-split-minimal-tree"
).find_best_split
predict_tree = load_solution("decision-trees-best-split-minimal-tree").predict_tree


def build_tree_pre_pruned(
    input: np.ndarray, labels: np.ndarray, max_depth: int, min_samples_leaf: int = 1
) -> dict:
    """A tree in which no leaf has fewer than min_samples_leaf rows,
    with the most frequent label as "default" in each node.

    input: (N, D). labels: (N,).
    """
    ...


def prune_tree(tree: dict, input_val: np.ndarray, labels_val: np.ndarray) -> dict:
    """The tree without the branches that do no better than a leaf on rows that it has
    not seen, (M, D) and (M,)."""
    ...
