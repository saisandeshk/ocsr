import numpy as np

from _load import load_solution

build_regression_tree = load_solution(
    "decision-trees-regression-trees"
).build_regression_tree


def negative_gradient(
    targets: np.ndarray, predictions: np.ndarray, loss: str = "squared"
) -> np.ndarray:
    """In which direction each prediction should move. targets and predictions: (N,).
    Returns (N,).

    loss: "squared", "absolute" or "logistic".
    """
    if loss == "squared":
        return targets - predictions
    if loss == "absolute":
        return np.sign(targets - predictions)
    if loss == "logistic":
        return targets - 1 / (1 + np.exp(-predictions))
    raise ValueError(f'There is no loss "{loss}".')


def fit_tree_to_negative_gradient(
    input: np.ndarray,
    targets: np.ndarray,
    predictions: np.ndarray,
    max_depth: int,
    loss: str = "squared",
) -> dict:
    """A regression tree that predicts these moves from the features. input: (N, D)."""
    return build_regression_tree(
        input, negative_gradient(targets, predictions, loss), max_depth
    )
