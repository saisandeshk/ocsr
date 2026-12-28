import numpy as np


def rule(
    baskets: np.ndarray, left: list[int], right: list[int]
) -> tuple[float, float, float]:
    """Support, confidence and lift of the rule "who buys left also buys right".

    baskets: (N, d) of 0 and 1.
    """
    ...


def pair_lifts(baskets: np.ndarray) -> np.ndarray:
    """The lift of every pair of items, (d, d). baskets: (N, d) of 0 and 1."""
    ...
