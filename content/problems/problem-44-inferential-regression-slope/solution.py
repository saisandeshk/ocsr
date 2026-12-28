import numpy as np
from scipy import stats


def slope(x: np.ndarray, y: np.ndarray) -> tuple[float, float, float]:
    """The slope of the line through N points, its standard error,
    and the p-value for "there is no slope"."""
    dx, dy = x - x.mean(), y - y.mean()
    b = dx @ dy / (dx @ dx)
    rest = dy - b * dx
    error = np.sqrt(rest @ rest / (len(x) - 2) / (dx @ dx))
    return float(b), float(error), float(2 * stats.t.sf(abs(b) / error, len(x) - 2))


def planned_error(x: np.ndarray, sigma: float) -> float:
    """The standard error that a slope will have, measured at the places x, (N,),
    with this noise."""
    return float(sigma / np.sqrt(np.sum((x - x.mean()) ** 2)))
