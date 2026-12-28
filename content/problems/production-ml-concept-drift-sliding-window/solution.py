import numpy as np


def cusum(
    values: np.ndarray, mean: float, std: float, k: float = 0.5, h: float = 5.0
) -> tuple[int, int] | tuple[None, None]:
    """The day of the alarm and the day on which the climb began, or (None, None).

    values: (T,), one per day.
    """
    total, start = 0.0, 0
    for day, value in enumerate(values):
        total = max(0.0, total + (value - mean) / std - k)
        if total > h:
            return day, start
        if total == 0:
            start = day + 1
    return None, None
