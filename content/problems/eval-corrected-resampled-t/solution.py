import numpy as np


def corrected_resampled_t(diffs: np.ndarray, n_train: int, n_test: int) -> float:
    """The mean difference by its uncertainty,
    corrected for splits that share their rows.

    diffs: (k,), the difference of two models on each split.
    n_train, n_test: the rows of a split.
    """
    d = np.asarray(diffs, dtype=float)
    if len(d) < 2 or (d == d[0]).all():
        raise ValueError(
            "The differences must vary, and there must be at least two of them."
        )
    if n_train <= 0 or n_test <= 0:
        raise ValueError(
            f"A split with {n_train} training and {n_test} test rows makes no sense."
        )
    return float(d.mean() / np.sqrt((1 / len(d) + n_test / n_train) * d.var(ddof=1)))
