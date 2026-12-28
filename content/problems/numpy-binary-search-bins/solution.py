import numpy as np


def drawer(values: np.ndarray, limits: np.ndarray) -> np.ndarray:
    """The number of the drawer, (N,), in which each value lies. Drawer k begins at limits[k]."""
    return np.searchsorted(limits, values, side="right") - 1


def tax(income: np.ndarray, limits: np.ndarray, rates: np.ndarray) -> np.ndarray:
    """The tax for each income, (N,), if each part of it is taxed with the rate, (K,), of its drawer."""
    below = np.append(0.0, np.cumsum(rates[:-1] * np.diff(limits)))
    k = drawer(income, limits)
    return below[k] + rates[k] * (income - limits[k])
