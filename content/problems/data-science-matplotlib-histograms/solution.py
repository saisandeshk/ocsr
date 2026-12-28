import numpy as np
from matplotlib.axes import Axes


def compare(
    ax: Axes, groups: dict[str, np.ndarray], boxes: int
) -> tuple[np.ndarray, dict[str, np.ndarray]]:
    """The outlines of several histograms with the same boxes and the area 1 each.

    The edges, (B + 1,), and heights, (B,).
    """
    everything = np.concatenate(list(groups.values()))
    edges = np.linspace(everything.min(), everything.max(), boxes + 1)
    heights = {}
    for name, values in groups.items():
        counts, _ = np.histogram(values, edges)
        heights[name] = counts / len(values) / np.diff(edges)
        ax.stairs(heights[name], edges, label=f"{name} ({len(values):,})")
    ax.legend()
    return edges, heights
