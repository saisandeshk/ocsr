from collections.abc import Hashable, Iterable

import numpy as np


def factorize(labels: Iterable[Hashable]) -> tuple[np.ndarray, list]:
    """The number of each row's label, (N,), and the list of the labels in the order
    of their first appearance."""
    ...


def group_mean(codes: np.ndarray, values: np.ndarray, groups: int) -> np.ndarray:
    """The mean of the values with each code from 0 to groups - 1, without the gaps.

    codes, values: (N,).
    """
    ...
