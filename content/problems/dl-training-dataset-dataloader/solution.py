from typing import Iterator

import numpy as np


class ArrayDataset:
    """Examples from two arrays with one row each.

    features: (N, ...). targets: (N, ...).
    """

    def __init__(self, features: np.ndarray, targets: np.ndarray):
        self.features = features
        self.targets = targets

    def __len__(self) -> int:
        """The number of examples."""
        return len(self.features)

    def __getitem__(self, idx: int) -> tuple:
        """One example, (features, target)."""
        return self.features[idx], self.targets[idx]


class DataLoader:
    """Batches of a dataset.

    With shuffle, every pass has a new random order, and a seed repeats them all.
    """

    def __init__(
        self, dataset, batch_size: int, shuffle: bool = False, seed: int | None = None
    ):
        self.dataset = dataset
        self.batch_size = batch_size
        self.shuffle = shuffle
        self.rng = np.random.default_rng(
            seed
        )  # made once, so that every pass draws a new order from it

    def __iter__(self) -> Iterator[tuple[np.ndarray, np.ndarray]]:
        """One pass: pairs (batch_x, batch_y), each with up to batch_size examples along
        the first axis."""
        n = len(self.dataset)
        order = self.rng.permutation(n) if self.shuffle else np.arange(n)
        for start in range(0, n, self.batch_size):
            xs, ys = zip(
                *(self.dataset[i] for i in order[start : start + self.batch_size])
            )
            yield np.stack(xs), np.stack(ys)

    def __len__(self) -> int:
        """The number of batches in a pass."""
        return -(-len(self.dataset) // self.batch_size)  # rounded up
