import numpy as np


def train_test_split(
    input: np.ndarray, labels: np.ndarray, test_size: float, seed: int | None = None
) -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
    """Training rows, test rows, training labels and test labels.

    input: (N, ...). labels: (N,).
    """
    rows = np.random.default_rng(seed).permutation(len(input))
    count = round(len(input) * test_size)
    test, train = rows[:count], rows[count:]
    return input[train], input[test], labels[train], labels[test]


def k_fold_split(
    n_samples: int, k: int, seed: int | None = None
) -> list[tuple[np.ndarray, np.ndarray]]:
    """k pairs of row numbers, (training, test).

    Every row is in exactly one of the test sets.
    """
    if not 2 <= k <= n_samples:
        raise ValueError(f"{n_samples} rows cannot be dealt into {k} parts")
    parts = np.array_split(np.random.default_rng(seed).permutation(n_samples), k)
    return [(np.concatenate(parts[:i] + parts[i + 1 :]), parts[i]) for i in range(k)]
