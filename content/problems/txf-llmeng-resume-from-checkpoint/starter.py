import numpy as np


class Pages:
    """Endless batches of row numbers from 0 to n - 1, shuffled anew in each epoch,
    from a place that can be saved."""

    def __init__(self, n: int, batch: int, seed: int):
        ...

    def __iter__(self):
        return self

    def __next__(self) -> np.ndarray:
        """The next batch of row numbers, (batch,)."""
        ...

    def state(self) -> dict:
        """Where it stands, as a small dictionary of whole numbers."""
        ...

    def load(self, state: dict) -> None:
        """Goes to the place that state() has given."""
        ...
