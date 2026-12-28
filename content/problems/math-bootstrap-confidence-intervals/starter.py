from collections.abc import Callable

import numpy as np


def bootstrap_resample(x: np.ndarray, rng: np.random.Generator) -> np.ndarray:
    """As many values as x has, drawn from it with each one put back.

    x: (N,). Returns (N,).
    """
    ...


def bootstrap_confidence_interval(
    x: np.ndarray,
    statistic_fn: Callable[[np.ndarray], float],
    n_bootstrap: int = 1000,
    confidence: float = 0.95,
    seed: int | None = None,
) -> tuple[float, float]:
    """Where the middle part of the statistic lies over many samples, as (low, high)."""
    ...
