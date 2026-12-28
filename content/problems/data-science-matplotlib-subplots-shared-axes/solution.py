import matplotlib.pyplot as plt
import numpy as np
from matplotlib.axes import Axes
from matplotlib.figure import Figure


def panels(x: np.ndarray, series: dict[str, np.ndarray]) -> tuple[Figure, list[Axes]]:
    """One panel below the other for each entry of `series`, with one x axis for all."""
    fig, axes = plt.subplots(len(series), 1, sharex=True, squeeze=False)
    for ax, (name, values) in zip(axes[:, 0], series.items(), strict=True):
        ax.plot(x, values)
        ax.set_ylabel(name)
    return fig, list(axes[:, 0])


def indexed(series: dict[str, np.ndarray]) -> dict[str, np.ndarray]:
    """Each entry in percent of its first value."""
    return {name: 100 * values / values[0] for name, values in series.items()}
