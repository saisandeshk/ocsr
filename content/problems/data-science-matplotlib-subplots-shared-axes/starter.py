import matplotlib.pyplot as plt
import numpy as np
from matplotlib.axes import Axes
from matplotlib.figure import Figure


def panels(x: np.ndarray, series: dict[str, np.ndarray]) -> tuple[Figure, list[Axes]]:
    """One panel below the other for each entry of `series`, with one x axis for all."""
    ...


def indexed(series: dict[str, np.ndarray]) -> dict[str, np.ndarray]:
    """Each entry in percent of its first value."""
    ...
