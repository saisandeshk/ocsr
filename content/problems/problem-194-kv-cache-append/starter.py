import numpy as np


class GrowingCache:
    """Rows of d numbers, in memory that doubles when it is full."""

    def __init__(self, d: int, room: int = 4):
        """An empty cache with room for so many rows."""
        ...

    def __len__(self) -> int:
        """The number of rows in the cache."""
        ...

    def append(self, rows: np.ndarray) -> np.ndarray:
        """Adds rows (n, d) and returns a view of all rows so far."""
        ...

    def cut(self, length: int) -> None:
        """Keeps the first `length` rows only."""
        ...
