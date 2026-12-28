import numpy as np


def epsilon_loss(input: np.ndarray, target: np.ndarray, epsilon: float) -> float:
    """The mean of max(0, |miss| - epsilon). Both arrays have the same shape."""
    ...


def flattest_line(
    x: np.ndarray, y: np.ndarray, epsilon: float
) -> tuple[float, float] | None:
    """(slope, intercept) of the flattest line that misses no point by more
    than epsilon. x, y: (N,)."""
    ...
