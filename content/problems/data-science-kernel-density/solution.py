import numpy as np


def density(x: np.ndarray, grid: np.ndarray, h: float) -> np.ndarray:
    """The mean of bells of width h on the values x, (N,),
    at the places of the grid, (G,). Returns (G,)."""
    z = (grid[:, None] - x) / h
    return np.exp(-(z**2) / 2).mean(axis=1) / (h * np.sqrt(2 * np.pi))


def bandwidth(x: np.ndarray) -> float:
    """The width of the bells by Silverman's rule, for values x, (N,)."""
    q1, q3 = np.percentile(x, [25, 75])
    return 0.9 * min(x.std(ddof=1), (q3 - q1) / 1.34) * len(x) ** -0.2


def hills(grid: np.ndarray, f: np.ndarray) -> np.ndarray:
    """The places of the grid, (G,), at which the curve f, (G,),
    is higher than on both sides."""
    top = (f[1:-1] > f[:-2]) & (f[1:-1] > f[2:])
    return grid[1:-1][top]
