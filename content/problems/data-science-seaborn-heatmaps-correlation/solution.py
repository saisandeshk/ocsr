import numpy as np
from matplotlib.axes import Axes
from matplotlib.image import AxesImage


def chain(C: np.ndarray) -> np.ndarray:
    """An order of the columns, (D,), in which each one is followed by the most similar
    one that is left."""
    left = np.abs(C)
    order = [0]
    for _ in range(len(C) - 1):
        left[:, order[-1]] = -1
        order.append(int(left[order[-1]].argmax()))
    return np.array(order)


def heat_map(ax: Axes, C: np.ndarray, names: list[str]) -> AxesImage:
    """The correlations, (D, D), as colors from -1 to 1,
    with similar columns next to each other."""
    order = chain(C)
    labels = [names[i] for i in order]
    ax.set_xticks(range(len(C)), labels)
    ax.set_yticks(range(len(C)), labels)
    return ax.imshow(C[order][:, order], cmap="RdBu_r", vmin=-1, vmax=1)
