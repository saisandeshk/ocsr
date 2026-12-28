import numpy as np


def cusum(
    values: np.ndarray, mean: float, std: float, k: float = 0.5, h: float = 5.0
) -> tuple[int, int] | tuple[None, None]:
    """The day of the alarm and the day on which the climb began, or (None, None).

    values: (T,), one per day.
    """
    ...
