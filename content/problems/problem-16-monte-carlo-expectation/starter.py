import numpy as np


def mean_profit(baked: int, demand: np.ndarray, cost: float, price: float) -> float:
    """The mean profit per day with this many baked.

    demand: (N,), what was wanted on each day.
    """
    ...


def best_number(
    options: np.ndarray, demand: np.ndarray, cost: float, price: float
) -> int:
    """The entry of options, (M,), with the highest mean profit."""
    ...
