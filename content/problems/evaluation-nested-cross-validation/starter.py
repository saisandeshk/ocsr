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
    ...
