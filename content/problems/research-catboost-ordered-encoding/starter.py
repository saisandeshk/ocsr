from collections import defaultdict

import numpy as np


def leave_one_out(cats: list, y: np.ndarray) -> np.ndarray:
    """For each row, the mean of y, (N,), over all other rows of its category."""
    ...


def ordered(cats: list, y: np.ndarray, prior: float, a: float) -> np.ndarray:
    """For each row, the smoothed mean of y, (N,),
    over the rows of its category that stand before it."""
    ...
