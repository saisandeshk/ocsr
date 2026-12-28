import numpy as np

from _load import load_solution

fit_tree_to_negative_gradient = load_solution(
    "ensembles-gradient-boosting-negative-gradient"
).fit_tree_to_negative_gradient
predict_regression_tree = load_solution(
    "decision-trees-regression-trees"
).predict_regression_tree


def train_gradient_boosting(
    input: np.ndarray,
    targets: np.ndarray,
    n_trees: int,
    max_depth: int,
    learning_rate: float,
) -> tuple[float, list[dict]]:
    """The mean of the targets, and n_trees trees that each learn what is still missing.

    input: (N, D). targets: (N,).
    """
    start = float(targets.mean())
    predictions, trees = np.full(len(targets), start), []
    for _ in range(n_trees):
        tree = fit_tree_to_negative_gradient(input, targets, predictions, max_depth)
        predictions = predictions + learning_rate * predict_regression_tree(tree, input)
        trees.append(tree)
    return start, trees


def predict_gradient_boosting(
    initial_prediction: float,
    trees: list[dict],
    learning_rate: float,
    input: np.ndarray,
) -> np.ndarray:
    """The predictions (M,) for any rows, (M, D)."""
    predictions = np.full(len(input), float(initial_prediction))
    for tree in trees:
        predictions += learning_rate * predict_regression_tree(tree, input)
    return predictions
