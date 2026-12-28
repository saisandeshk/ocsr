import numpy as np


def valley(N: np.ndarray, loss: np.ndarray) -> float:
    """The size at the bottom of the best parabola through the losses, over ln(N).

    N, loss: (K,).
    """
    ...


def power_law(x: np.ndarray, y: np.ndarray) -> tuple[float, float]:
    """The (a, b) of the line that is closest to ln(y) = ln(a) + b * ln(x)."""
    ...
