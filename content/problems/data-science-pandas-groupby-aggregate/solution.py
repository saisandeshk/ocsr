from collections.abc import Hashable, Iterable

import numpy as np


def factorize(labels: Iterable[Hashable]) -> tuple[np.ndarray, list]:
    """The number of each row's label, (N,), and the list of the labels in the order
    of their first appearance."""
    number: dict = {}
    codes = np.array(
        [number.setdefault(label, len(number)) for label in labels], dtype=int
    )
    return codes, list(number)


def group_mean(codes: np.ndarray, values: np.ndarray, groups: int) -> np.ndarray:
    """The mean of the values with each code from 0 to groups - 1, without the gaps.

    codes, values: (N,).
    """
    there = ~np.isnan(values)
    counts = np.bincount(codes[there], minlength=groups)
    sums = np.bincount(codes[there], weights=values[there], minlength=groups)
    return np.where(counts > 0, sums / np.maximum(counts, 1), np.nan)
