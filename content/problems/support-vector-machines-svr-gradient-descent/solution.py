import numpy as np


def epsilon_loss(input: np.ndarray, target: np.ndarray, epsilon: float) -> float:
    """The mean of max(0, |miss| - epsilon). Both arrays have the same shape."""
    return float(np.maximum(0, np.abs(input - target) - epsilon).mean())


def flattest_line(
    x: np.ndarray, y: np.ndarray, epsilon: float
) -> tuple[float, float] | None:
    """(slope, intercept) of the flattest line that misses no point by more
    than epsilon. x, y: (N,)."""
    i, j = np.triu_indices(len(x), k=1)
    run, rise = x[j] - x[i], y[j] - y[i]
    middle, room = rise / run, 2 * epsilon / np.abs(run)
    low, high = (middle - room).max(), (middle + room).min()
    if low > high + 1e-9:
        return None
    slope = max(low, min(high, 0.0))
    rest = y - slope * x
    return float(slope), float((rest.min() + rest.max()) / 2)
