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
    ...


def fit_tree_to_negative_gradient(
    input: np.ndarray,
    targets: np.ndarray,
    predictions: np.ndarray,
    max_depth: int,
    loss: str = "squared",
) -> dict:
    """A regression tree that predicts these moves from the features. input: (N, D)."""
    ...
