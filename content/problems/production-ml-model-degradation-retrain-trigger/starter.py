import numpy as np


def daily_cost(loss: np.ndarray, training: float) -> np.ndarray:
    """The mean cost per day if one trains every 1, 2, ..., N days.

    loss: (N,), the cost of a day by the model's age.
    """
    ...


def best_interval(loss: np.ndarray, training: float) -> int:
    """The number of days between two trainings that is cheapest,
    and the smallest of several."""
    ...
