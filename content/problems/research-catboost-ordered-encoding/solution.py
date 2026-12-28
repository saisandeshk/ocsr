from collections import defaultdict

import numpy as np


def leave_one_out(cats: list, y: np.ndarray) -> np.ndarray:
    """For each row, the mean of y, (N,), over all other rows of its category."""
    total, count = defaultdict(float), defaultdict(int)
    for c, value in zip(cats, y, strict=True):
        total[c] += value
        count[c] += 1
    mean = y.mean()
    return np.array(
        [
            (total[c] - v) / (count[c] - 1) if count[c] > 1 else mean
            for c, v in zip(cats, y, strict=True)
        ]
    )


def ordered(cats: list, y: np.ndarray, prior: float, a: float) -> np.ndarray:
    """For each row, the smoothed mean of y, (N,),
    over the rows of its category that stand before it."""
    total, count, result = defaultdict(float), defaultdict(int), np.empty(len(y))
    for i, (c, value) in enumerate(zip(cats, y, strict=True)):
        result[i] = (total[c] + a * prior) / (count[c] + a)
        total[c] += value
        count[c] += 1
    return result
