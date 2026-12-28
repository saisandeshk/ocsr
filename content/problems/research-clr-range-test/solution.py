import math
from collections.abc import Callable

import numpy as np


def range_test(
    step: Callable[[float], float],
    low: float,
    high: float,
    steps: int,
    smooth: float = 0.8,
) -> tuple[float, list[float]]:
    """A tenth of the rate with the lowest smoothed loss,
    and the rates that were tried before it exploded.

    step(lr): makes one training step with this rate and returns the loss.
    """
    tried, losses = [], []
    for lr in np.geomspace(low, high, steps).tolist():
        loss = step(lr)
        s = loss if not losses else smooth * losses[-1] + (1 - smooth) * loss
        if not math.isfinite(loss) or losses and s > 4 * min(losses):
            break
        tried.append(lr)
        losses.append(s)
    return tried[int(np.argmin(losses))] / 10, tried
