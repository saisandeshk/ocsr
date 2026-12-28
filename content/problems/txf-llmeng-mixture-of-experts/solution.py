from collections.abc import Callable

import numpy as np


def route(x: np.ndarray, W: np.ndarray, k: int) -> tuple[np.ndarray, np.ndarray]:
    """The numbers of the best k experts for each word, best first,
    and their weights, both (N, k).

    x: (N, d). W: (d, E).
    """
    scores = x @ W
    chosen = np.argsort(-scores, axis=1, kind="stable")[:, :k]
    best = np.take_along_axis(scores, chosen, axis=1)
    weights = np.exp(best - best[:, :1])
    return chosen, weights / weights.sum(axis=1, keepdims=True)


def mixture(
    x: np.ndarray,
    W: np.ndarray,
    experts: list[Callable[[np.ndarray], np.ndarray]],
    k: int,
) -> np.ndarray:
    """The weighted sum of what the k experts of each word say, (N, d).

    Each expert is called at most once.
    """
    chosen, weights = route(x, W, k)
    out = np.zeros(x.shape)
    for e, expert in enumerate(experts):
        rows, places = np.nonzero(chosen == e)
        if len(rows):
            out[rows] += weights[rows, places, None] * expert(x[rows])
    return out
