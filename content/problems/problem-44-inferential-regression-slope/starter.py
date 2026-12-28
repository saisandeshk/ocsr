import numpy as np
from scipy import stats


def slope(x: np.ndarray, y: np.ndarray) -> tuple[float, float, float]:
    """The slope of the line through N points, its standard error,
    and the p-value for "there is no slope"."""
    ...


def planned_error(x: np.ndarray, sigma: float) -> float:
    """The standard error that a slope will have, measured at the places x, (N,),
    with this noise."""
    ...
