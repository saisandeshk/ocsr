import math

import numpy as np


def cascade(
    sure: np.ndarray,
    small: np.ndarray,
    large: np.ndarray,
    price: tuple[float, float],
    limit: float,
) -> tuple[float, float]:
    """The mean accuracy and the mean cost if the large model is asked whenever
    the small one is less sure than limit.

    sure: (N,), the confidence of the small model.
    small, large: (N,), booleans, whether each model is right.
    """
    ...


def best_limit(
    sure: np.ndarray,
    small: np.ndarray,
    large: np.ndarray,
    price: tuple[float, float],
    budget: float,
) -> float | None:
    """The limit with the highest accuracy whose mean cost is within
    the budget, or None."""
    ...
