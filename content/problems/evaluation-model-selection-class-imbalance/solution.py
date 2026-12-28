import numpy as np


def stratified_folds(labels: np.ndarray, k: int, seed: int | None = None) -> np.ndarray:
    """The part, 0 to k - 1, of each row, with every class and all rows dealt evenly.

    labels, result: (N,).
    """
    classes, counts = np.unique(labels, return_counts=True)
    if counts.min() < k:
        raise ValueError(
            f"the class {classes[counts.argmin()]} has fewer than {k} rows"
        )
    rng = np.random.default_rng(seed)
    order = np.concatenate(
        [rng.permutation(np.flatnonzero(labels == c)) for c in classes]
    )
    folds = np.empty(len(labels), dtype=int)
    folds[order] = np.arange(len(labels)) % k
    return folds
