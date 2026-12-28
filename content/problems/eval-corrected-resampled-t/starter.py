import numpy as np


def corrected_resampled_t(diffs: np.ndarray, n_train: int, n_test: int) -> float:
    """The mean difference by its uncertainty,
    corrected for splits that share their rows.

    diffs: (k,), the difference of two models on each split.
    n_train, n_test: the rows of a split.
    """
    ...
