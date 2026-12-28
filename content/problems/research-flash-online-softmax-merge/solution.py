import math

import numpy as np


def summary(scores: np.ndarray, values: np.ndarray) -> tuple[float, float, np.ndarray]:
    """The largest score, the sum of the weights and the weighted sum
    of the values, (D,).
    scores: (N,), values: (N, D). The weights are exp(score - largest score)."""
    m = float(scores.max())
    weights = np.exp(scores - m)
    return m, float(weights.sum()), weights @ values


def merge(
    a: tuple[float, float, np.ndarray], b: tuple[float, float, np.ndarray]
) -> tuple[float, float, np.ndarray]:
    """The summary of two blocks together, from the summaries of each."""
    m = max(a[0], b[0])
    of_a, of_b = math.exp(a[0] - m), math.exp(b[0] - m)
    return m, of_a * a[1] + of_b * b[1], of_a * a[2] + of_b * b[2]
