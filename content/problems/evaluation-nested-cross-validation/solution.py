from collections.abc import Callable
from typing import Any

import numpy as np

from _load import load_solution

k_fold_split = load_solution("evaluation-splitting-and-resampling").k_fold_split
grid_search = load_solution("evaluation-grid-search").grid_search


def nested_cross_validation(
    input: np.ndarray,
    labels: np.ndarray,
    param_grid: dict[str, list[Any]],
    k_outer: int,
    k_inner: int,
    train_and_predict_fn: Callable[
        [dict[str, Any], np.ndarray, np.ndarray, np.ndarray], np.ndarray
    ],
    score_fn: Callable[[np.ndarray, np.ndarray], float],
    seed: int | None = None,
) -> list[float]:
    """A score for each outer part, on rows that had no part in the choice
    of the setting. input: (N, D). labels: (N,)."""

    def grade(params, X, y, X_test, y_test):
        return score_fn(y_test, train_and_predict_fn(params, X, y, X_test))

    scores = []
    for train, test in k_fold_split(len(input), k_outer, seed=seed):
        X, y = (
            input[train],
            labels[train],
        )  # the row numbers of the inner split belong to these two

        def score(params, X=X, y=y):
            parts = k_fold_split(len(X), k_inner, seed=seed)
            return float(
                np.mean([grade(params, X[a], y[a], X[b], y[b]) for a, b in parts])
            )

        best = grid_search(param_grid, score)["best_params"]
        scores.append(grade(best, X, y, input[test], labels[test]))
    return scores
