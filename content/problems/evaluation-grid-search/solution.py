import itertools
from collections.abc import Callable
from typing import Any


def generate_param_combinations(
    param_grid: dict[str, list[Any]],
) -> list[dict[str, Any]]:
    """A dict for each combination of the values. The last name runs fastest."""
    return [
        dict(zip(param_grid, values))
        for values in itertools.product(*param_grid.values())
    ]


def grid_search(
    param_grid: dict[str, list[Any]],
    fit_and_score_fn: Callable[[dict[str, Any]], float],
) -> dict[str, Any]:
    """Tries all combinations: {"best_params", "best_score", "all_scores"}.

    A higher score is better.
    """
    best_params, best_score, all_scores = None, float("-inf"), []
    for params in generate_param_combinations(param_grid):
        score = fit_and_score_fn(
            dict(params)
        )  # a copy: the function may take things out of it
        all_scores.append((params, score))
        if score > best_score:  # never true for nan
            best_params, best_score = params, score
    return {
        "best_params": best_params,
        "best_score": best_score,
        "all_scores": all_scores,
    }
