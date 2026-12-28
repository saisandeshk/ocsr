import matplotlib.pyplot as plt
import numpy as np
from matplotlib.axes import Axes
from matplotlib.figure import Figure


def small_multiples(
    x: np.ndarray, series: dict[str, np.ndarray], columns: int
) -> tuple[Figure, dict[str, Axes]]:
    """A grid with a small picture for each entry, all others in gray behind it,
    and the same scales for all."""
    ...
