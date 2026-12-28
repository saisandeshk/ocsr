import numpy as np


def mean_profit(baked: int, demand: np.ndarray, cost: float, price: float) -> float:
    """The mean profit per day with this many baked.

    demand: (N,), what was wanted on each day.
    """
    return float((price * np.minimum(demand, baked)).mean() - cost * baked)


def best_number(
    options: np.ndarray, demand: np.ndarray, cost: float, price: float
) -> int:
    """The entry of options, (M,), with the highest mean profit."""
    return int(
        options[np.argmax([mean_profit(b, demand, cost, price) for b in options])]
    )
