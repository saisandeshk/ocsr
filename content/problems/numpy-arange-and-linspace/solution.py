import math

import numpy as np


def grid(start: float, stop: float, step: float) -> np.ndarray:
    """start, start + step, start + 2 * step, ... before stop, as floats."""
    if step == 0:
        raise ValueError("a step of 0 never arrives")
    count = math.ceil((stop - start) / step - 1e-3)
    return start + np.arange(max(count, 0)) * float(step)
