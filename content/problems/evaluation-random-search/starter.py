from collections.abc import Callable
from typing import Any

import numpy as np


def sample_params(space: dict[str, Any], rng: np.random.Generator) -> dict[str, Any]:
    """One combination.

    A list gives one of its items, ("uniform", low, high)
    and ("log", low, high) a number.
    """
    ...


def random_search(
    space: dict[str, Any],
    n_iter: int,
    fit_and_score_fn: Callable[[dict[str, Any]], float],
    seed: int | None = None,
) -> dict[str, Any]:
    """Tries n_iter drawn combinations: {"best_params", "best_score", "all_scores"}.

    A higher score is better.
    """
    ...
