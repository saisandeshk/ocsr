import math

import numpy as np


def summary(scores: np.ndarray, values: np.ndarray) -> tuple[float, float, np.ndarray]:
    """The largest score, the sum of the weights and the weighted sum
    of the values, (D,).
    scores: (N,), values: (N, D). The weights are exp(score - largest score)."""
    ...


def merge(
    a: tuple[float, float, np.ndarray], b: tuple[float, float, np.ndarray]
) -> tuple[float, float, np.ndarray]:
    """The summary of two blocks together, from the summaries of each."""
    ...
