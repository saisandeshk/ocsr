import numpy as np

from _load import load_solution

build_tree = load_solution("decision-trees-best-split-minimal-tree").build_tree
predict_tree = load_solution("decision-trees-best-split-minimal-tree").predict_tree


def adaboost_train(
    input: np.ndarray,
    labels: np.ndarray,
    n_rounds: int,
    max_depth: int = 1,
    seed: int | None = None,
) -> list[tuple[dict, float]]:
    """Trees that each care most about the rows that were wrong before,
    with their say in the vote.

    input: (N, D). labels: (N,), each -1 or 1.
    """
    ...


def adaboost_predict(
    ensemble: list[tuple[dict, float]], input: np.ndarray
) -> np.ndarray:
    """The vote of the trees for each row, -1 or 1. input: (M, D). Returns (M,)."""
    ...
