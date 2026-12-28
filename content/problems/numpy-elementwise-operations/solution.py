import numpy as np


def growth(prices: np.ndarray) -> np.ndarray:
    """The relative change from each day to the next. prices: (N,). Returns (N - 1,)."""
    return prices[1:] / prices[:-1] - 1


def drawdown(prices: np.ndarray) -> np.ndarray:
    """How far each price is below the highest one so far, as a share of it.

    prices: (N,). Returns (N,).
    """
    return prices / np.maximum.accumulate(prices) - 1
