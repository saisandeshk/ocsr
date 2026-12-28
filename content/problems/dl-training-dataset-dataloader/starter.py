from typing import Iterator

import numpy as np


class ArrayDataset:
    """Examples from two arrays with one row each.

    features: (N, ...). targets: (N, ...).
    """

    def __init__(self, features: np.ndarray, targets: np.ndarray):
        ...

    def __len__(self) -> int:
        """The number of examples."""
        ...

    def __getitem__(self, idx: int) -> tuple:
        """One example, (features, target)."""
        ...


class DataLoader:
    """Batches of a dataset.

    With shuffle, every pass has a new random order, and a seed repeats them all.
    """

    def __init__(
        self, dataset, batch_size: int, shuffle: bool = False, seed: int | None = None
    ):
        ...

    def __iter__(self) -> Iterator[tuple[np.ndarray, np.ndarray]]:
        """One pass: pairs (batch_x, batch_y), each with up to batch_size examples along
        the first axis."""
        ...

    def __len__(self) -> int:
        """The number of batches in a pass."""
        ...
