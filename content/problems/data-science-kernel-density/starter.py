import numpy as np


def density(x: np.ndarray, grid: np.ndarray, h: float) -> np.ndarray:
    """The mean of bells of width h on the values x, (N,),
    at the places of the grid, (G,). Returns (G,)."""
    ...


def bandwidth(x: np.ndarray) -> float:
    """The width of the bells by Silverman's rule, for values x, (N,)."""
    ...


def hills(grid: np.ndarray, f: np.ndarray) -> np.ndarray:
    """The places of the grid, (G,), at which the curve f, (G,),
    is higher than on both sides."""
    ...
