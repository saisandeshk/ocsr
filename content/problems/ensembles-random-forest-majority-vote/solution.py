import numpy as np

from _load import load_solution

predict_tree = load_solution("decision-trees-best-split-minimal-tree").predict_tree


def random_forest_predict(trees: list[dict], input: np.ndarray) -> np.ndarray:
    """The label that most trees give to each row, the smallest one in a draw.

    input: (M, D). Returns (M,).
    """
    votes = np.array([predict_tree(tree, input) for tree in trees])  # (trees, rows)
    labels = np.unique(votes)
    counts = (votes == labels[:, None, None]).sum(axis=1)  # (labels, rows)
    return labels[counts.argmax(axis=0)]
