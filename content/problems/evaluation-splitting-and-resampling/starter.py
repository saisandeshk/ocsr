import numpy as np


def train_test_split(
    input: np.ndarray, labels: np.ndarray, test_size: float, seed: int | None = None
) -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
    """Training rows, test rows, training labels and test labels.

    input: (N, ...). labels: (N,).
    """
    ...


def k_fold_split(
    n_samples: int, k: int, seed: int | None = None
) -> list[tuple[np.ndarray, np.ndarray]]:
    """k pairs of row numbers, (training, test).

    Every row is in exactly one of the test sets.
    """
    ...
