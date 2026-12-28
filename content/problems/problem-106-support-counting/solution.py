import numpy as np


def rule(
    baskets: np.ndarray, left: list[int], right: list[int]
) -> tuple[float, float, float]:
    """Support, confidence and lift of the rule "who buys left also buys right".

    baskets: (N, d) of 0 and 1.
    """
    has_left = (baskets[:, left] != 0).all(axis=1)
    has_right = (baskets[:, right] != 0).all(axis=1)
    support = (has_left & has_right).mean()
    confidence = support / has_left.mean()
    return float(support), float(confidence), float(confidence / has_right.mean())


def pair_lifts(baskets: np.ndarray) -> np.ndarray:
    """The lift of every pair of items, (d, d). baskets: (N, d) of 0 and 1."""
    table = baskets.astype(float)
    together = table.T @ table / len(table)
    alone = np.diag(together)
    return together / np.outer(alone, alone)
