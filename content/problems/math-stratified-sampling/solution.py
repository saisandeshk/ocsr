import numpy as np


def stratified_split(
    labels: np.ndarray, share: float, seed: int | None = None
) -> tuple[np.ndarray, np.ndarray]:
    """The rows for training and for testing, with the same share of every class
    in the test. labels: (N,)."""
    rng = np.random.default_rng(seed)
    in_test = np.zeros(len(labels), dtype=bool)
    for label in np.unique(labels):
        rows = np.flatnonzero(labels == label)
        if len(rows) < 2:
            raise ValueError(
                f"the class {label} has a single row, and cannot be in both parts"
            )
        count = min(max(round(share * len(rows)), 1), len(rows) - 1)
        in_test[rng.choice(rows, size=count, replace=False)] = True
    return np.flatnonzero(~in_test), np.flatnonzero(in_test)
