import numpy as np
from matplotlib.axes import Axes


def compare(
    ax: Axes, groups: dict[str, np.ndarray], boxes: int
) -> tuple[np.ndarray, dict[str, np.ndarray]]:
    """The outlines of several histograms with the same boxes and the area 1 each.

    The edges, (B + 1,), and heights, (B,).
    """
    ...
