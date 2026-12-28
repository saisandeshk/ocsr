import numpy as np


def drawer(values: np.ndarray, limits: np.ndarray) -> np.ndarray:
    """The number of the drawer, (N,), in which each value lies. Drawer k begins at limits[k]."""
    ...


def tax(income: np.ndarray, limits: np.ndarray, rates: np.ndarray) -> np.ndarray:
    """The tax for each income, (N,), if each part of it is taxed with the rate, (K,), of its drawer."""
    ...
