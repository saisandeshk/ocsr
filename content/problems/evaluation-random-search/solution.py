import math
from collections.abc import Callable
from typing import Any

import numpy as np


def sample_params(space: dict[str, Any], rng: np.random.Generator) -> dict[str, Any]:
    """One combination.

    A list gives one of its items, ("uniform", low, high)
    and ("log", low, high) a number.
    """

    def draw(where):
        if isinstance(where, list):
            return where[rng.integers(len(where))]
        kind, low, high = where
        if kind == "uniform":
            return rng.uniform(low, high)
        if kind == "log":
            return math.exp(rng.uniform(math.log(low), math.log(high)))
        raise ValueError(f'the kind is {kind!r}, and can be "uniform" or "log"')

    return {name: draw(where) for name, where in space.items()}


def random_search(
    space: dict[str, Any],
    n_iter: int,
    fit_and_score_fn: Callable[[dict[str, Any]], float],
    seed: int | None = None,
) -> dict[str, Any]:
    """Tries n_iter drawn combinations: {"best_params", "best_score", "all_scores"}.

    A higher score is better.
    """
    rng = np.random.default_rng(seed)
    best_params, best_score, all_scores = None, float("-inf"), []
    for _ in range(n_iter):
        params = sample_params(space, rng)
        score = fit_and_score_fn(dict(params))
        all_scores.append((params, score))
        if score > best_score:
            best_params, best_score = params, score
    return {
        "best_params": best_params,
        "best_score": best_score,
        "all_scores": all_scores,
    }
