import numpy as np


def valley(N: np.ndarray, loss: np.ndarray) -> float:
    """The size at the bottom of the best parabola through the losses, over ln(N).

    N, loss: (K,).
    """
    bend, slope, _ = np.polyfit(np.log(N), loss, 2)
    if bend <= 0:
        raise ValueError("the losses do not form a bowl")
    return float(np.exp(-slope / (2 * bend)))


def power_law(x: np.ndarray, y: np.ndarray) -> tuple[float, float]:
    """The (a, b) of the line that is closest to ln(y) = ln(a) + b * ln(x)."""
    b, start = np.polyfit(np.log(x), np.log(y), 1)
    return float(np.exp(start)), float(b)
