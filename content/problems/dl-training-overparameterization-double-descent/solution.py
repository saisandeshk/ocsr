from collections.abc import Callable

import numpy as np


def errors(
    W: np.ndarray, X: np.ndarray, y: np.ndarray, X_new: np.ndarray, y_new: np.ndarray
) -> tuple[float, float]:
    """The mean squared errors on the examples that the output weights were fitted to,
    and on new ones.

    W: (d, width). X: (n, d). y: (n,).
    """
    hidden, hidden_new = np.maximum(X @ W, 0), np.maximum(X_new @ W, 0)
    a = np.linalg.lstsq(hidden, y, rcond=None)[0]
    return float(np.mean((hidden @ a - y) ** 2)), float(
        np.mean((hidden_new @ a - y_new) ** 2)
    )


def curve(widths: list[int], trials: int, make_data: Callable, d: int) -> np.ndarray:
    """The median of both errors over all trials, for each width, (len(widths), 2)."""
    rows = []
    for width in widths:
        pairs = []
        for trial in range(trials):
            rng = np.random.default_rng(trial)
            data = make_data(rng)
            pairs.append(errors(rng.normal(size=(d, width)) / np.sqrt(d), *data))
        rows.append(np.median(pairs, axis=0))
    return np.array(rows)


def worst_width(widths: list[int], result: np.ndarray) -> int:
    """The width with the largest error on new examples."""
    return widths[int(np.argmax(result[:, 1]))]
