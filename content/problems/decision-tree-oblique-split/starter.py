import numpy as np

from _load import load_solution

information_gain = load_solution("decision-trees-information-gain").information_gain
find_best_split = load_solution(
    "decision-trees-best-split-minimal-tree"
).find_best_split


def oblique_gain(
    X: np.ndarray, labels: np.ndarray, w: np.ndarray, threshold: float
) -> float:
    """What the question "x · w at most the threshold?" gains.

    X: (N, D). labels: (N,). w: (D,).
    """
    ...


def best_direction(
    X: np.ndarray, labels: np.ndarray, directions: np.ndarray
) -> tuple[np.ndarray, float, float] | None:
    """The best slanted question as (w, threshold, gain),
    with w among the rows of directions, (M, D), or None."""
    ...


# Ready to use:


def straight_tree(
    X: np.ndarray, y: np.ndarray, X_new: np.ndarray, y_new: np.ndarray, depth: int
) -> float:
    """How often an ordinary tree of this depth, grown on X and y,
    is right on the new rows."""
    trees = load_solution("decision-trees-best-split-minimal-tree")
    return float(
        np.mean(trees.predict_tree(trees.build_tree(X, y, depth), X_new) == y_new)
    )
