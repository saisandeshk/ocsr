import matplotlib.pyplot as plt
import numpy as np
from matplotlib.axes import Axes
from matplotlib.figure import Figure


def small_multiples(
    x: np.ndarray, series: dict[str, np.ndarray], columns: int
) -> tuple[Figure, dict[str, Axes]]:
    """A grid with a small picture for each entry, all others in gray behind it,
    and the same scales for all."""
    rows = -(-len(series) // columns)
    fig, grid = plt.subplots(rows, columns, sharex=True, sharey=True, squeeze=False)
    axes = dict(zip(series, grid.flat, strict=False))
    for name, ax in axes.items():
        for other, values in series.items():
            if other != name:
                ax.plot(x, values, color="0.85")
        ax.plot(x, series[name], color="tab:blue")
        ax.set_title(name)
    for ax in list(grid.flat)[len(series) :]:
        ax.set_visible(False)
    return fig, axes
