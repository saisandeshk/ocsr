import numpy as np
from matplotlib.axes import Axes
from matplotlib.image import AxesImage


def chain(C: np.ndarray) -> np.ndarray:
    """An order of the columns, (D,), in which each one is followed by the most similar
    one that is left."""
    ...


def heat_map(ax: Axes, C: np.ndarray, names: list[str]) -> AxesImage:
    """The correlations, (D, D), as colors from -1 to 1,
    with similar columns next to each other."""
    ...
