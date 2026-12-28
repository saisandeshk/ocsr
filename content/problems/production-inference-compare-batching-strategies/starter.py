import numpy as np


def serve(
    arrivals: np.ndarray, start: float, per_row: float, most: int
) -> tuple[np.ndarray, list[int]]:
    """When each request is done, (N,), and the size of each batch,
    if a free worker takes all who wait.

    arrivals: (N,), sorted. A call with n rows takes start + n * per_row.
    """
    ...
