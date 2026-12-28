import numpy as np
from matplotlib.axes import Axes

LABELS = {"spread": "runs: mean ± 1 std", "mean": "mean ± 2 std errors"}


def band(runs: np.ndarray, kind: str) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Mean, lower and upper edge for each step, (T,), of runs, (R, T).

    kind is "spread" or "mean".
    """
    mean, std = runs.mean(axis=0), runs.std(axis=0, ddof=1)
    half = std if kind == "spread" else 2 * std / np.sqrt(len(runs))
    return mean, mean - half, mean + half


def draw_band(ax: Axes, x: np.ndarray, runs: np.ndarray, kind: str) -> None:
    """The mean of the runs, (R, T), as a line with a band around it,
    and what the band means in the legend."""
    mean, low, high = band(runs, kind)
    ax.plot(x, mean)
    ax.fill_between(x, low, high, alpha=0.25, label=LABELS[kind])
    ax.legend()
