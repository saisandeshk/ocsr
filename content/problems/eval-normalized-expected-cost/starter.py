import itertools

import numpy as np


def miss_share(p: float, miss_cost: float, false_cost: float) -> float:
    """How much of the largest possible damage comes from misses,
    for a share p of positive cases."""
    ...


def cost_lines(rates: np.ndarray, s: np.ndarray) -> np.ndarray:
    """The cost of each model at each place, (M, S).

    rates: (M, 2), miss rate and false alarm rate. s: (S,).
    """
    ...


def best_ranges(rates: np.ndarray) -> list[tuple[int, float, float]]:
    """(model, from, to) for each range of s, ascending from 0 to 1,
    in which one model is the cheapest."""
    ...
