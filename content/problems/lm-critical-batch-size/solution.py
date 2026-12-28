import math

import numpy as np


def critical_batch(grads: np.ndarray) -> float:
    """The batch size at which noise and signal are equal,
    from the gradients of single rows, (n, D)."""
    noise = float(grads.var(axis=0, ddof=1).sum())
    if noise == 0:
        return 0.0
    mean = grads.mean(axis=0)
    signal = float(mean @ mean) - noise / len(grads)
    return noise / signal if signal > 0 else math.inf


def steps_needed(batch: float, critical: float, least: float) -> float:
    """The number of steps with this batch size,
    if an infinitely large batch needs the number least."""
    return least * (1 + critical / batch)
