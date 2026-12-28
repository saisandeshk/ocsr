import numpy as np


def build_histogram(values: np.ndarray, n_bins: int) -> np.ndarray:
    """The n_bins + 1 borders of bins of equal width,
    from the smallest to the largest of values, (N,)."""
    return np.linspace(values.min(), values.max(), n_bins + 1)


def _mixed(counts: np.ndarray) -> np.ndarray:
    """The Gini impurity of each row of counts, times the number of its members.

    Without members it is 0.
    """
    members = counts.sum(axis=-1)
    return members - (counts**2).sum(axis=-1) / np.maximum(members, 1)


def find_best_split_histogram(
    input: np.ndarray, labels: np.ndarray, n_bins: int
) -> tuple[int, float, float] | None:
    """The best question "feature <= border", as (feature, threshold, gain), or None.

    input: (N, D). labels: (N,).
    """
    kinds, kind = np.unique(labels, return_inverse=True)
    best, most = None, 0.0
    for feature in range(input.shape[1]):
        borders = build_histogram(input[:, feature], n_bins)[1:-1]
        counts = np.zeros((n_bins, len(kinds)))
        # A value on a border belongs to the bin before it,
        # because the question is "at most".
        np.add.at(counts, (np.searchsorted(borders, input[:, feature]), kind), 1)
        left = counts.cumsum(axis=0)[:-1]
        gains = (
            _mixed(counts.sum(axis=0))
            - _mixed(left)
            - _mixed(counts.sum(axis=0) - left)
        ) / len(labels)
        if len(gains) and gains.max() > most + 1e-12:
            i = np.flatnonzero(gains > gains.max() - 1e-12)[0]
            best, most = (feature, float(borders[i]), float(gains[i])), gains[i]
    return best
