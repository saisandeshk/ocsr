from collections.abc import Iterable

import numpy as np


def degree_errors(
    x: np.ndarray,
    y: np.ndarray,
    degrees: Iterable[int],
    folds: list[tuple[np.ndarray, np.ndarray]],
) -> np.ndarray:
    """The mean squared error on the test rows of each fold, (degrees, folds).

    x, y: (N,).
    """

    def error(degree, train, test):
        curve = np.polyfit(x[train], y[train], degree)
        return np.mean((np.polyval(curve, x[test]) - y[test]) ** 2)

    return np.array(
        [[error(degree, train, test) for train, test in folds] for degree in degrees]
    )


def simplest_good_one(errors: np.ndarray) -> tuple[int, int]:
    """The row with the smallest mean, and the first row within one standard error
    of it. errors: (P, K)."""
    means = errors.mean(axis=1)
    best = int(means.argmin())
    limit = means[best] + errors[best].std(ddof=1) / np.sqrt(errors.shape[1])
    return best, int((means <= limit).argmax())
