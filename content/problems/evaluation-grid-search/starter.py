from collections.abc import Callable
from typing import Any


def generate_param_combinations(
    param_grid: dict[str, list[Any]],
) -> list[dict[str, Any]]:
    """A dict for each combination of the values. The last name runs fastest."""
    ...


def grid_search(
    param_grid: dict[str, list[Any]],
    fit_and_score_fn: Callable[[dict[str, Any]], float],
) -> dict[str, Any]:
    """Tries all combinations: {"best_params", "best_score", "all_scores"}.

    A higher score is better.
    """
    ...
