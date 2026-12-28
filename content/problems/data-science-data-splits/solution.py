from collections import Counter

import numpy as np


def group_folds(groups: np.ndarray, k: int) -> np.ndarray:
    """The fold (0 to k - 1) of each row, shape (N,).

    All rows of a group share one fold. groups: (N,), labels.
    """
    sizes = Counter(groups.tolist())
    if len(sizes) < k:
        raise ValueError(f"{len(sizes)} groups cannot fill {k} folds")
    rows = [0] * k
    fold = {}
    for group, size in sizes.most_common():
        fold[group] = int(np.argmin(rows))
        rows[fold[group]] += size
    return np.array([fold[g] for g in groups.tolist()])
