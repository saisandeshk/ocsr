import numpy as np
from matplotlib.axes import Axes

LABELS = {"spread": "runs: mean ± 1 std", "mean": "mean ± 2 std errors"}


def band(runs: np.ndarray, kind: str) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Mean, lower and upper edge for each step, (T,), of runs, (R, T).

    kind is "spread" or "mean".
    """
    ...


def draw_band(ax: Axes, x: np.ndarray, runs: np.ndarray, kind: str) -> None:
    """The mean of the runs, (R, T), as a line with a band around it,
    and what the band means in the legend."""
    ...
