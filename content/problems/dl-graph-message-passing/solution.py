from collections.abc import Callable
from typing import Literal

import numpy as np


def message_passing(
    x: np.ndarray,
    edges: np.ndarray,
    message: Callable[[np.ndarray, np.ndarray], np.ndarray],
    gather: Literal["sum", "mean", "max"] = "sum",
) -> np.ndarray:
    """What each node gathers, (N, M).

    x is (N, D), edges (E, 2) with rows (sender, receiver).
    """
    senders, receivers = edges[:, 0], edges[:, 1]
    m = message(x[senders], x[receivers])
    count = np.bincount(receivers, minlength=len(x))[:, None]
    if gather == "max":
        out = np.full((len(x), m.shape[1]), -np.inf)
        np.maximum.at(out, receivers, m)
        return np.where(count > 0, out, 0)
    out = np.zeros((len(x), m.shape[1]))
    np.add.at(out, receivers, m)
    return out / np.maximum(count, 1) if gather == "mean" else out
