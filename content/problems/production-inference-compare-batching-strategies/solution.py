import numpy as np


def serve(
    arrivals: np.ndarray, start: float, per_row: float, most: int
) -> tuple[np.ndarray, list[int]]:
    """When each request is done, (N,), and the size of each batch,
    if a free worker takes all who wait.

    arrivals: (N,), sorted. A call with n rows takes start + n * per_row.
    """
    finished, sizes = np.empty(len(arrivals)), []
    free, first = 0.0, 0
    while first < len(arrivals):
        now = max(free, arrivals[first])
        waiting = int(np.searchsorted(arrivals, now, side="right")) - first
        n = min(waiting, most)
        free = now + start + n * per_row
        finished[first : first + n] = free
        sizes.append(n)
        first += n
    return finished, sizes
