from collections import Counter

import numpy as np


def group_folds(groups: np.ndarray, k: int) -> np.ndarray:
    """The fold (0 to k - 1) of each row, shape (N,).

    All rows of a group share one fold. groups: (N,), labels.
    """
    ...
