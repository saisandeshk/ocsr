import numpy as np
from matplotlib.axes import Axes
from matplotlib.collections import QuadMesh
from matplotlib.colors import LogNorm


def count_boxes(
    x: np.ndarray, y: np.ndarray, cells: int
) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """The edges along x and along y, (cells + 1,),
    and how many points are in each box, (cells along y, cells along x)."""
    ...


def heat(ax: Axes, x: np.ndarray, y: np.ndarray, cells: int) -> QuadMesh:
    """The number of points in each box as a color on a logarithmic scale.

    Empty boxes stay empty.
    """
    ...
