import math
from collections import deque

import numpy as np


def servers(
    load: np.ndarray, each: float, target: float, patience: int, least: int = 1
) -> np.ndarray:
    """How many servers run in each minute, (T,):
    the largest need of the last patience minutes. load: (T,)."""
    need = (
        np.maximum(np.ceil(load / (each * target) * (1 - 1e-9)), least)
        .astype(int)
        .tolist()
    )
    running = np.empty(len(load), dtype=int)
    window: deque[int] = deque()  # minutes whose needs fall from the front to the back
    for t, n in enumerate(need):
        while window and need[window[-1]] <= n:
            window.pop()
        window.append(t)
        if window[0] <= t - patience:
            window.popleft()
        running[t] = need[window[0]]
    return running
