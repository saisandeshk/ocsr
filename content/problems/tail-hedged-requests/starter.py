import math

import numpy as np


def page_quantile(times: np.ndarray, n: int, q: float) -> float:
    """The time in which the share q of all pages with n answers is finished."""
    ...


def hedge(times: np.ndarray, delay: float) -> tuple[np.ndarray, float]:
    """All possible times with a second request after `delay`, each as often as it is
    likely, and the mean number of requests."""
    ...


# Ready to use:


def quantile(values: np.ndarray, q: float) -> float:
    """The smallest value such that the share q of all values is not larger."""
    rank = max(1, math.ceil(q * len(values) - 1e-9))
    return np.partition(values, rank - 1)[rank - 1]
