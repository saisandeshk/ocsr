import math

import numpy as np


def critical_batch(grads: np.ndarray) -> float:
    """The batch size at which noise and signal are equal,
    from the gradients of single rows, (n, D)."""
    ...


def steps_needed(batch: float, critical: float, least: float) -> float:
    """The number of steps with this batch size,
    if an infinitely large batch needs the number least."""
    ...
