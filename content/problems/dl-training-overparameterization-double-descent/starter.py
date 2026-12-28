from collections.abc import Callable

import numpy as np


def errors(
    W: np.ndarray, X: np.ndarray, y: np.ndarray, X_new: np.ndarray, y_new: np.ndarray
) -> tuple[float, float]:
    """The mean squared errors on the examples that the output weights were fitted to,
    and on new ones.

    W: (d, width). X: (n, d). y: (n,).
    """
    ...


def curve(widths: list[int], trials: int, make_data: Callable, d: int) -> np.ndarray:
    """The median of both errors over all trials, for each width, (len(widths), 2)."""
    ...


def worst_width(widths: list[int], result: np.ndarray) -> int:
    """The width with the largest error on new examples."""
    ...
